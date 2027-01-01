import asyncio
import csv
import datetime
import io
import json
import os
import time
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from backend.database import (
    close_pool,
    hash_password,
    init_db,
    log_audit,
    needs_rehash,
    normalize_email,
    transaction,
    verify_password,
)
from backend.simulator import simulator
from backend.mqtt_bridge import mqtt_bridge


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    await simulator.start()
    mqtt_bridge.start(
        loop=asyncio.get_running_loop(),
        on_telemetry=simulator.broadcast,
    )
    yield
    mqtt_bridge.stop()
    await simulator.stop()
    close_pool()


app = FastAPI(
    title="Smart Farm API",
    version="1.0.0",
    description="REST & SSE API for Smart Farm Device Management System",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_rate_buckets: Dict[str, List[float]] = defaultdict(list)


@app.middleware("http")
async def security_and_rate_limit(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path != "/api/v1/stream/realtime":
        ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (
            request.client.host if request.client else "unknown"
        )
        is_login = path == "/api/v1/auth/login" and request.method == "POST"
        key = f"{ip}:{'login' if is_login else 'api'}"
        limit = 5 if is_login else 120
        now = time.monotonic()
        bucket = [t for t in _rate_buckets[key] if now - t < 60.0]
        if len(bucket) >= limit:
            _rate_buckets[key] = bucket
            return JSONResponse(status_code=429, content={"detail": "Too Many Requests"})
        bucket.append(now)
        _rate_buckets[key] = bucket
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(psycopg.IntegrityError)
@app.exception_handler(psycopg.DataError)
async def invalid_data_handler(request: Request, exc: psycopg.Error):
    # CSDL từ chối dữ liệu sai ràng buộc (vd Zone không tồn tại, giờ sai định dạng, ngưỡng min > max)
    return JSONResponse(status_code=400, content={"detail": "Dữ liệu không hợp lệ hoặc tham chiếu không tồn tại"})


# ==========================================
# Pydantic Schemas
# ==========================================
class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None


class ControlRequest(BaseModel):
    action: str  # "ON" or "OFF"
    duration_minutes: Optional[int] = None


class ThresholdItem(BaseModel):
    metric: str
    warning_min: float
    warning_max: float
    danger_min: float
    danger_max: float
    auto_actions: Optional[List[Dict[str, Any]]] = None


class UpdateThresholdsRequest(BaseModel):
    thresholds: List[ThresholdItem]


class ScheduleCreateRequest(BaseModel):
    device_id: int
    start_time: str
    duration_minutes: int
    days_of_week: List[int]
    is_active: bool = True


class AlertAckRequest(BaseModel):
    note: str


class UserCreateRequest(BaseModel):
    email: str
    full_name: str
    password: str
    role: str  # "ADMIN" or "OPERATOR"
    assigned_farm_ids: Optional[List[int]] = None


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    assigned_farm_ids: Optional[List[int]] = None


class FarmCreateRequest(BaseModel):
    name: str
    location: str
    total_area: float


class ZoneCreateRequest(BaseModel):
    name: str
    crop_type: str
    area_m2: float
    description: Optional[str] = None


class DeviceCreateRequest(BaseModel):
    hardware_uid: str
    name: str
    type: str  # "SENSOR" or "ACTUATOR"
    metrics: List[str]
    zone_id: int
    is_simulated: bool = True


# ==========================================
# 1. Auth Module (SCR-01 | UC-01)
# ==========================================
def _client_ip(request: Request) -> str:
    return request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (
        request.client.host if request.client else "127.0.0.1"
    )


def _parse_iso_datetime(raw: str, end_of_day: bool = False) -> datetime.datetime:
    s = raw.strip()
    try:
        if len(s) == 10:
            d = datetime.date.fromisoformat(s)
            t = datetime.time.max if end_of_day else datetime.time.min
            return datetime.datetime.combine(d, t, tzinfo=datetime.timezone.utc)
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt
    except ValueError:
        raise HTTPException(status_code=400, detail="Định dạng thời gian from/to không hợp lệ")


def _resolve_session_user(token: str) -> dict:
    try:
        session_uuid = uuid.UUID(token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Token không hợp lệ")

    with transaction() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.email, u.full_name, u.role, u.is_active,
                   s.id AS session_id, s.revoked_at,
                   (s.expires_at <= now()) AS is_expired
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.id = %s
            """,
            (session_uuid,),
        ).fetchone()

    if not row:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập không hợp lệ")
    if row["revoked_at"] is not None:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập đã đăng xuất")
    if row["is_expired"]:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập đã hết hạn")
    if not row["is_active"]:
        raise HTTPException(status_code=403, detail="Tài khoản đã bị vô hiệu hóa")

    return {
        "id": row["id"],
        "email": row["email"],
        "full_name": row["full_name"],
        "role": row["role"],
        "session_id": row["session_id"],
    }


def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Chưa xác thực")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Chưa xác thực")
    return _resolve_session_user(token)


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="Chỉ Quản trị viên (ADMIN) mới có quyền thực hiện")
    return user


def _assert_farm_access(conn, user: dict, farm_id: int) -> None:
    if user["role"] == "ADMIN":
        return
    assigned = conn.execute(
        "SELECT 1 FROM user_farms WHERE user_id = %s AND farm_id = %s",
        (user["id"], farm_id),
    ).fetchone()
    if not assigned:
        raise HTTPException(status_code=403, detail="Bạn không có quyền truy cập nông trại này")


def _assert_zone_access(conn, user: dict, zone_id: int) -> int:
    zone = conn.execute("SELECT farm_id FROM zones WHERE id = %s", (zone_id,)).fetchone()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone không tồn tại")
    _assert_farm_access(conn, user, zone["farm_id"])
    return zone["farm_id"]


def _assert_device_access(conn, user: dict, device_id: int):
    dev = conn.execute(
        """
        SELECT d.id, d.name, d.zone_id, d.metrics, d.is_simulated,
               z.name AS zone_name, z.farm_id, f.name AS farm_name
        FROM devices d
        JOIN zones z ON z.id = d.zone_id
        JOIN farms f ON f.id = z.farm_id
        WHERE d.id = %s
        """,
        (device_id,),
    ).fetchone()
    if not dev:
        raise HTTPException(status_code=404, detail="Thiết bị không tồn tại")
    _assert_farm_access(conn, user, dev["farm_id"])
    return dev


def _assert_alert_access(conn, user: dict, alert_id: int):
    alert = conn.execute(
        """
        SELECT a.id, a.zone_id, a.device_id, a.status, a.note,
               z.name AS zone_name, z.farm_id, f.name AS farm_name, d.name AS device_name
        FROM alerts a
        JOIN zones z ON z.id = a.zone_id
        JOIN farms f ON f.id = z.farm_id
        LEFT JOIN devices d ON d.id = a.device_id
        WHERE a.id = %s
        """,
        (alert_id,),
    ).fetchone()
    if not alert:
        raise HTTPException(status_code=404, detail="Cảnh báo không tồn tại")
    _assert_farm_access(conn, user, alert["farm_id"])
    return alert


def _resolve_default_zone_id(conn, user: dict, farm_id: Optional[int]) -> int:
    if farm_id is not None:
        _assert_farm_access(conn, user, farm_id)
        zone = conn.execute("SELECT id FROM zones WHERE farm_id = %s ORDER BY id LIMIT 1", (farm_id,)).fetchone()
        return zone["id"] if zone else -1
    if user["role"] == "OPERATOR":
        farm = conn.execute(
            "SELECT farm_id FROM user_farms WHERE user_id = %s ORDER BY farm_id LIMIT 1",
            (user["id"],),
        ).fetchone()
        if not farm:
            raise HTTPException(status_code=403, detail="Bạn chưa được phân công nông trại nào")
        zone = conn.execute(
            "SELECT id FROM zones WHERE farm_id = %s ORDER BY id LIMIT 1",
            (farm["farm_id"],),
        ).fetchone()
        return zone["id"] if zone else -1
    zone = conn.execute("SELECT id FROM zones ORDER BY id LIMIT 1").fetchone()
    return zone["id"] if zone else 1


@app.post("/api/v1/auth/login")
def login(req: LoginRequest, request: Request):
    email = normalize_email(req.email)
    session_id = None
    with transaction() as conn:
        user = conn.execute(
            "SELECT id, email, password_hash, full_name, role, is_active FROM users WHERE lower(email) = %s",
            (email,),
        ).fetchone()
        if user and verify_password(req.password, user["password_hash"]):
            if not user["is_active"]:
                raise HTTPException(status_code=403, detail="Tài khoản đã bị vô hiệu hóa")
            if needs_rehash(user["password_hash"]):
                conn.execute(
                    "UPDATE users SET password_hash = %s WHERE id = %s",
                    (hash_password(req.password), user["id"]),
                )
            # Tính created_at và expires_at từ cùng mốc now() của SQL để tránh vi phạm CHECK <= 24h
            session_id = conn.execute(
                """
                INSERT INTO sessions (user_id, created_at, expires_at)
                VALUES (%s, now(), now() + INTERVAL '24 hours')
                RETURNING id
                """,
                (user["id"],),
            ).fetchone()["id"]
        else:
            raise HTTPException(status_code=401, detail="Email hoặc mật khẩu không chính xác")

    log_audit(
        user["id"],
        user["full_name"],
        user["role"],
        "LOGIN",
        "Đăng nhập hệ thống",
        f"Đăng nhập thành công từ {user['email']}",
        ip_address=_client_ip(request),
        old_value=None,
        new_value={"email": user["email"], "session_id": str(session_id)},
    )

    return {
        "success": True,
        "data": {
            "access_token": str(session_id),
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "full_name": user["full_name"],
                "role": user["role"],
            },
        },
        "message": "Đăng nhập thành công",
    }


@app.get("/api/v1/auth/me")
def get_me(user: dict = Depends(get_current_user)):
    return {
        "success": True,
        "data": {
            "id": user["id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"],
        },
    }


@app.put("/api/v1/auth/me")
def update_me(req: ProfileUpdateRequest, request: Request, user: dict = Depends(get_current_user)):
    new_full_name = None
    if req.full_name is not None:
        new_full_name = req.full_name.strip()
        if not new_full_name:
            raise HTTPException(status_code=400, detail="Họ và tên không được để trống")

    if req.new_password is not None:
        if len(req.new_password) < 6:
            raise HTTPException(status_code=400, detail="Mật khẩu mới tối thiểu 6 ký tự")
        if not req.current_password:
            raise HTTPException(status_code=400, detail="Cần nhập mật khẩu hiện tại")

    with transaction() as conn:
        row = conn.execute(
            "SELECT id, email, full_name, role, password_hash FROM users WHERE id = %s",
            (user["id"],),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Tài khoản không tồn tại")

        updated_name = new_full_name if new_full_name is not None else row["full_name"]
        updated_hash = row["password_hash"]
        changed_fields = []
        if new_full_name is not None and new_full_name != row["full_name"]:
            changed_fields.append("full_name")
        if req.new_password is not None:
            if not verify_password(req.current_password, row["password_hash"]):
                raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không đúng")
            updated_hash = hash_password(req.new_password)
            changed_fields.append("password")

        if changed_fields:
            conn.execute(
                "UPDATE users SET full_name = %s, password_hash = %s WHERE id = %s",
                (updated_name, updated_hash, user["id"]),
            )

    if changed_fields:
        diff_parts = []
        if new_full_name is not None and new_full_name != row["full_name"]:
            diff_parts.append(f"full_name: {row['full_name']} -> {updated_name}")
        if req.new_password is not None:
            diff_parts.append("password: *** -> *** (đã đổi)")
        log_audit(
            user["id"],
            updated_name,
            user["role"],
            "PROFILE_UPDATE",
            "Cập nhật hồ sơ cá nhân",
            "; ".join(diff_parts),
            ip_address=_client_ip(request),
            old_value={"full_name": row["full_name"], "password_changed": False},
            new_value={"full_name": updated_name, "password_changed": req.new_password is not None},
        )

    return {
        "success": True,
        "data": {
            "id": row["id"],
            "email": row["email"],
            "full_name": updated_name,
            "role": row["role"],
        },
        "message": "Cập nhật hồ sơ cá nhân thành công",
    }


@app.post("/api/v1/auth/logout")
def logout(request: Request, user: dict = Depends(get_current_user)):
    with transaction() as conn:
        conn.execute(
            "UPDATE sessions SET revoked_at = now() WHERE id = %s AND revoked_at IS NULL",
            (user["session_id"],),
        )
    log_audit(
        user["id"],
        user["full_name"],
        user["role"],
        "LOGOUT",
        "Đăng xuất hệ thống",
        f"Hủy phiên của {user['email']} (active -> revoked)",
        ip_address=_client_ip(request),
        old_value={"session_id": str(user["session_id"]), "revoked": False},
        new_value={"session_id": str(user["session_id"]), "revoked": True},
    )
    return {"success": True, "message": "Đăng xuất thành công"}


# ==========================================
# 2. Live Dashboard Module (SCR-02 | UC-06, G1, G3)
# ==========================================
@app.get("/api/v1/dashboard/summary")
def get_dashboard_summary(farm_id: Optional[int] = Query(None), user: dict = Depends(get_current_user)):
    with transaction() as conn:
        if not farm_id:
            if user["role"] == "OPERATOR":
                farm = conn.execute(
                    """
                    SELECT f.id, f.name
                    FROM farms f
                    JOIN user_farms uf ON uf.farm_id = f.id
                    WHERE uf.user_id = %s
                    ORDER BY f.id LIMIT 1
                    """,
                    (user["id"],),
                ).fetchone()
                if not farm:
                    raise HTTPException(status_code=403, detail="Bạn chưa được phân công nông trại nào")
                farm_id = farm["id"]
                farm_name = farm["name"]
            else:
                farm = conn.execute("SELECT id, name FROM farms ORDER BY id LIMIT 1").fetchone()
                farm_id = farm["id"] if farm else 1
                farm_name = farm["name"] if farm else "Trang trại mẫu"
        else:
            _assert_farm_access(conn, user, farm_id)
            f = conn.execute("SELECT name FROM farms WHERE id = %s", (farm_id,)).fetchone()
            farm_name = f["name"] if f else "Trang trại"

        total_zones = conn.execute("SELECT COUNT(*) FROM zones WHERE farm_id = %s", (farm_id,)).fetchone()[0]
        devices = conn.execute(
            """
            SELECT COUNT(*) AS total, COUNT(*) FILTER (WHERE d.status = 'ONLINE') AS online
            FROM devices d JOIN zones z ON d.zone_id = z.id
            WHERE z.farm_id = %s
            """,
            (farm_id,),
        ).fetchone()
        active_alerts = conn.execute(
            """
            SELECT COUNT(*) FROM alerts a JOIN zones z ON a.zone_id = z.id
            WHERE z.farm_id = %s AND a.status = 'UNACKNOWLEDGED'
            """,
            (farm_id,),
        ).fetchone()[0]

    return {
        "success": True,
        "data": {
            "farm_id": farm_id,
            "farm_name": farm_name,
            "total_zones": total_zones,
            "total_devices": devices["total"],
            "devices_online": devices["online"],
            "active_alerts_count": active_alerts,
        },
    }


@app.get("/api/v1/zones/{zone_id}/telemetry/latest")
def get_latest_telemetry(zone_id: int, user: dict = Depends(get_current_user)):
    metrics_res = {}
    with transaction() as conn:
        _assert_zone_access(conn, user, zone_id)
        zone = conn.execute("SELECT name, crop_type FROM zones WHERE id = %s", (zone_id,)).fetchone()
        if not zone:
            raise HTTPException(status_code=404, detail="Zone không tồn tại")

        for m in ["TEMP", "HUMI", "SOIL", "LIGHT"]:
            row = conn.execute(
                """
                SELECT value, recorded_at FROM telemetry
                WHERE zone_id = %s AND metric = %s
                ORDER BY recorded_at DESC LIMIT 1
                """,
                (zone_id, m),
            ).fetchone()
            val = row["value"] if row else 25.0
            rec_at = row["recorded_at"] if row else datetime.datetime.now(datetime.timezone.utc)

            # check status
            thresh = conn.execute(
                "SELECT warning_min, warning_max, danger_min, danger_max FROM thresholds WHERE zone_id = %s AND metric = %s",
                (zone_id, m),
            ).fetchone()
            status_label = "NORMAL"
            if thresh:
                if val < thresh["danger_min"] or val > thresh["danger_max"]:
                    status_label = "CRITICAL"
                elif val < thresh["warning_min"] or val > thresh["warning_max"]:
                    status_label = "WARNING"

            unit = "°C" if m == "TEMP" else "%"
            metrics_res[m] = {"value": val, "unit": unit, "status": status_label, "updated_at": rec_at.isoformat()}

    return {
        "success": True,
        "data": {
            "zone_id": zone_id,
            "zone_name": zone["name"],
            "crop_type": zone["crop_type"],
            "metrics": metrics_res,
        },
    }


@app.get("/api/v1/zones/{zone_id}/telemetry/history")
def get_telemetry_history(zone_id: int, metric: str = "SOIL", range: str = "24h", user: dict = Depends(get_current_user)):
    with transaction() as conn:
        _assert_zone_access(conn, user, zone_id)
        rows = conn.execute(
            """
            SELECT recorded_at, value FROM telemetry
            WHERE zone_id = %s AND metric = %s
            ORDER BY recorded_at DESC LIMIT 50
            """,
            (zone_id, metric),
        ).fetchall()
    data = [{"timestamp": r["recorded_at"].isoformat(), "value": r["value"]} for r in reversed(rows)]
    return {"success": True, "data": data}


@app.get("/api/v1/zones/{zone_id}/telemetry/stream")
async def stream_telemetry(
    zone_id: int,
    authorization: Optional[str] = Header(None),
    token: Optional[str] = Query(None),
):
    raw_token = None
    if authorization and authorization.startswith("Bearer "):
        raw_token = authorization.split(" ", 1)[1].strip()
    elif token:
        raw_token = token.strip()
    if not raw_token:
        raise HTTPException(status_code=401, detail="Chưa xác thực")
    user = _resolve_session_user(raw_token)
    with transaction() as conn:
        _assert_zone_access(conn, user, zone_id)

    async def event_generator():
        q = simulator.subscribe()
        try:
            while True:
                packet = await q.get()
                if packet.get("data", {}).get("zone_id") == zone_id:
                    yield f"event: telemetry\ndata: {json.dumps(packet['data'])}\n\n"
        except asyncio.CancelledError:
            simulator.unsubscribe(q)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ==========================================
# 3. Device Control Module (SCR-03 | UC-07, UC-08, G3)
# ==========================================
@app.get("/api/v1/zones/{zone_id}/actuators")
def get_zone_actuators(zone_id: int, user: dict = Depends(get_current_user)):
    with transaction() as conn:
        _assert_zone_access(conn, user, zone_id)
        rows = conn.execute(
            """
            SELECT d.id, d.hardware_uid, d.name, d.type, d.metrics, d.status,
                   a.state, a.mode, a.last_action_at
            FROM devices d
            JOIN actuator_states a ON d.id = a.device_id
            WHERE d.zone_id = %s AND d.type = 'ACTUATOR'
            ORDER BY d.id
            """,
            (zone_id,),
        ).fetchall()

    res = []
    for r in rows:
        res.append(
            {
                "device_id": r["id"],
                "device_code": r["hardware_uid"],
                "name": r["name"],
                "type": r["type"],
                "metric": r["metrics"][0] if r["metrics"] else "PUMP",
                "state": r["state"],
                "mode": r["mode"],
                "status": r["status"],
                "last_action_at": r["last_action_at"].isoformat(),
            }
        )
    return {"success": True, "data": res}


@app.post("/api/v1/devices/{device_id}/control")
def control_device(device_id: int, req: ControlRequest, request: Request, user: dict = Depends(get_current_user)):
    if req.action not in ["ON", "OFF"]:
        raise HTTPException(status_code=400, detail="Action must be ON or OFF")

    now = datetime.datetime.now(datetime.timezone.utc)
    with transaction() as conn:
        dev = _assert_device_access(conn, user, device_id)
        prev = conn.execute(
            "SELECT state, mode FROM actuator_states WHERE device_id = %s",
            (device_id,),
        ).fetchone()
        old_state = prev["state"] if prev else None
        old_mode = prev["mode"] if prev else None
        conn.execute(
            "UPDATE actuator_states SET state = %s, mode = 'MANUAL', last_action_at = %s WHERE device_id = %s",
            (req.action, now, device_id),
        )

    if not dev["is_simulated"] and dev["metrics"]:
        mqtt_bridge.publish_actuator_command(dev["metrics"][0], req.action)

    new_val: Dict[str, Any] = {"state": req.action, "mode": "MANUAL"}
    duration_note = ""
    if req.duration_minutes is not None:
        new_val["duration_minutes"] = req.duration_minutes
        duration_note = f", thời lượng {req.duration_minutes} phút"

    log_audit(
        user["id"],
        user["full_name"],
        user["role"],
        "DEVICE_CONTROL",
        f"Điều khiển {dev['name']}: {req.action}",
        f"Chuyển trạng thái {old_state} ({old_mode}) -> {req.action} (MANUAL){duration_note}",
        farm_name=dev["farm_name"],
        zone_name=dev["zone_name"],
        device_name=dev["name"],
        ip_address=_client_ip(request),
        farm_id=dev["farm_id"],
        zone_id=dev["zone_id"],
        device_id=dev["id"],
        old_value={"state": old_state, "mode": old_mode},
        new_value=new_val,
    )

    return {
        "success": True,
        "data": {
            "device_id": device_id,
            "new_state": req.action,
            "executed_at": now.isoformat(),
            "ack_status": "SUCCESS",
        },
        "message": f"Đã gửi lệnh {req.action} thiết bị thành công",
    }


# ==========================================
# 4. Threshold & Schedule Module (SCR-04 | UC-09, UC-10, G4, G5)
# ==========================================
@app.get("/api/v1/zones/{zone_id}/thresholds")
def get_zone_thresholds(zone_id: int, user: dict = Depends(get_current_user)):
    with transaction() as conn:
        _assert_zone_access(conn, user, zone_id)
        rows = conn.execute(
            """
            SELECT id, zone_id, metric, warning_min, warning_max, danger_min, danger_max, auto_actions
            FROM thresholds WHERE zone_id = %s ORDER BY metric
            """,
            (zone_id,),
        ).fetchall()
    return {"success": True, "data": [dict(r) for r in rows]}


@app.put("/api/v1/zones/{zone_id}/thresholds")
def update_zone_thresholds(
    zone_id: int,
    req: UpdateThresholdsRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    with transaction() as conn:
        zone_ctx = conn.execute(
            """
            SELECT z.name AS zone_name, z.farm_id, f.name AS farm_name
            FROM zones z
            JOIN farms f ON f.id = z.farm_id
            WHERE z.id = %s
            """,
            (zone_id,),
        ).fetchone()
        existing_rows = conn.execute(
            """
            SELECT metric, warning_min, warning_max, danger_min, danger_max, auto_actions
            FROM thresholds
            WHERE zone_id = %s
            """,
            (zone_id,),
        ).fetchall()
        existing_by_metric = {r["metric"]: r for r in existing_rows}

        old_map: Dict[str, Any] = {}
        new_map: Dict[str, Any] = {}
        diff_parts: List[str] = []

        for item in req.thresholds:
            new_actions = item.auto_actions or []
            prev = existing_by_metric.get(item.metric)
            old_entry = (
                {
                    "warning_min": prev["warning_min"],
                    "warning_max": prev["warning_max"],
                    "danger_min": prev["danger_min"],
                    "danger_max": prev["danger_max"],
                    "auto_actions": prev["auto_actions"],
                }
                if prev
                else None
            )
            new_entry = {
                "warning_min": item.warning_min,
                "warning_max": item.warning_max,
                "danger_min": item.danger_min,
                "danger_max": item.danger_max,
                "auto_actions": new_actions,
            }
            old_map[item.metric] = old_entry
            new_map[item.metric] = new_entry
            if prev:
                diff_parts.append(
                    f"{item.metric}: warn [{prev['warning_min']}, {prev['warning_max']}] -> [{item.warning_min}, {item.warning_max}], "
                    f"danger [{prev['danger_min']}, {prev['danger_max']}] -> [{item.danger_min}, {item.danger_max}]"
                )
            else:
                diff_parts.append(
                    f"{item.metric}: null -> warn [{item.warning_min}, {item.warning_max}], "
                    f"danger [{item.danger_min}, {item.danger_max}]"
                )

            conn.execute(
                """
                INSERT INTO thresholds (zone_id, metric, warning_min, warning_max, danger_min, danger_max, auto_actions)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (zone_id, metric) DO UPDATE SET
                    warning_min = excluded.warning_min,
                    warning_max = excluded.warning_max,
                    danger_min = excluded.danger_min,
                    danger_max = excluded.danger_max,
                    auto_actions = excluded.auto_actions
                """,
                (
                    zone_id,
                    item.metric,
                    item.warning_min,
                    item.warning_max,
                    item.danger_min,
                    item.danger_max,
                    Jsonb(new_actions),
                ),
            )

    log_audit(
        admin["id"],
        admin["full_name"],
        admin["role"],
        "CONFIG_CHANGE",
        "Cập nhật ngưỡng an toàn",
        "; ".join(diff_parts),
        farm_name=zone_ctx["farm_name"] if zone_ctx else None,
        zone_name=zone_ctx["zone_name"] if zone_ctx else None,
        ip_address=_client_ip(request),
        farm_id=zone_ctx["farm_id"] if zone_ctx else None,
        zone_id=zone_id,
        old_value=old_map,
        new_value=new_map,
    )
    return {"success": True, "message": "Đã áp dụng cấu hình ngưỡng mới thành công"}


@app.get("/api/v1/zones/{zone_id}/schedules")
def get_zone_schedules(zone_id: int, user: dict = Depends(get_current_user)):
    with transaction() as conn:
        _assert_zone_access(conn, user, zone_id)
        rows = conn.execute(
            """
            SELECT s.id, d.zone_id, s.device_id, d.name AS device_name,
                   to_char(s.start_time, 'HH24:MI') AS start_time,
                   s.duration_minutes, s.days_of_week, s.is_active
            FROM schedules s
            JOIN devices d ON s.device_id = d.id
            WHERE d.zone_id = %s
            ORDER BY s.id
            """,
            (zone_id,),
        ).fetchall()
    return {"success": True, "data": [dict(r) for r in rows]}


@app.post("/api/v1/zones/{zone_id}/schedules")
def create_schedule(
    zone_id: int,
    req: ScheduleCreateRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    with transaction() as conn:
        device = conn.execute(
            """
            SELECT d.id, d.name AS device_name, z.name AS zone_name, z.farm_id, f.name AS farm_name
            FROM devices d
            JOIN zones z ON z.id = d.zone_id
            JOIN farms f ON f.id = z.farm_id
            WHERE d.id = %s AND d.zone_id = %s
            """,
            (req.device_id, zone_id),
        ).fetchone()
        if not device:
            raise HTTPException(status_code=400, detail="Thiết bị không thuộc Zone này")
        sched_id = conn.execute(
            """
            INSERT INTO schedules (device_id, start_time, duration_minutes, days_of_week, is_active)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
            """,
            (req.device_id, req.start_time, req.duration_minutes, Jsonb(req.days_of_week), req.is_active),
        ).fetchone()["id"]
    log_audit(
        admin["id"],
        admin["full_name"],
        admin["role"],
        "CONFIG_CHANGE",
        f"Tạo lịch trình #{sched_id}",
        f"null -> lịch #{sched_id} ({device['device_name']} {req.start_time}, {req.duration_minutes} phút)",
        farm_name=device["farm_name"],
        zone_name=device["zone_name"],
        device_name=device["device_name"],
        ip_address=_client_ip(request),
        farm_id=device["farm_id"],
        zone_id=zone_id,
        device_id=req.device_id,
        old_value=None,
        new_value={
            "id": sched_id,
            "device_id": req.device_id,
            "start_time": req.start_time,
            "duration_minutes": req.duration_minutes,
            "days_of_week": req.days_of_week,
            "is_active": req.is_active,
        },
    )
    return {"success": True, "data": {"id": sched_id}, "message": "Tạo lịch trình thành công"}


@app.delete("/api/v1/schedules/{schedule_id}")
def delete_schedule(schedule_id: int, request: Request, admin: dict = Depends(require_admin)):
    with transaction() as conn:
        existing = conn.execute(
            """
            SELECT s.id, s.device_id, to_char(s.start_time, 'HH24:MI') AS start_time,
                   s.duration_minutes, s.days_of_week, s.is_active,
                   d.name AS device_name, d.zone_id,
                   z.name AS zone_name, z.farm_id, f.name AS farm_name
            FROM schedules s
            JOIN devices d ON d.id = s.device_id
            JOIN zones z ON z.id = d.zone_id
            JOIN farms f ON f.id = z.farm_id
            WHERE s.id = %s
            """,
            (schedule_id,),
        ).fetchone()
        conn.execute("DELETE FROM schedules WHERE id = %s", (schedule_id,))
    if existing:
        log_audit(
            admin["id"],
            admin["full_name"],
            admin["role"],
            "CONFIG_CHANGE",
            f"Xóa lịch trình #{schedule_id}",
            f"lịch #{schedule_id} ({existing['device_name']} {existing['start_time']}, {existing['duration_minutes']} phút) -> đã xóa",
            farm_name=existing["farm_name"],
            zone_name=existing["zone_name"],
            device_name=existing["device_name"],
            ip_address=_client_ip(request),
            farm_id=existing["farm_id"],
            zone_id=existing["zone_id"],
            device_id=existing["device_id"],
            old_value={
                "id": existing["id"],
                "device_id": existing["device_id"],
                "start_time": existing["start_time"],
                "duration_minutes": existing["duration_minutes"],
                "days_of_week": existing["days_of_week"],
                "is_active": existing["is_active"],
            },
            new_value=None,
        )
    return {"success": True, "message": "Đã xóa lịch trình"}


# ==========================================
# 5. Alert Center Module (SCR-05 | UC-11, G6)
# ==========================================
@app.get("/api/v1/alerts")
def get_alerts(
    farm_id: Optional[int] = None,
    status: Optional[str] = None,
    page: int = 1,
    limit: int = 20,
    user: dict = Depends(get_current_user),
):
    where_sql = " WHERE 1=1"
    where_params: List[Any] = []

    with transaction() as conn:
        if farm_id:
            _assert_farm_access(conn, user, farm_id)
            where_sql += " AND z.farm_id = %s"
            where_params.append(farm_id)
        elif user["role"] == "OPERATOR":
            where_sql += " AND z.farm_id IN (SELECT farm_id FROM user_farms WHERE user_id = %s)"
            where_params.append(user["id"])

        if status:
            where_sql += " AND a.status = %s"
            where_params.append(status)

        query = (
            """
            SELECT a.id, z.farm_id, a.zone_id, z.name AS zone_name, a.device_id,
                   a.metric, a.severity, a.message, a.status, a.note, a.created_at
            FROM alerts a
            JOIN zones z ON a.zone_id = z.id
            """
            + where_sql
            + " ORDER BY a.created_at DESC, a.id DESC LIMIT %s OFFSET %s"
        )
        rows = conn.execute(query, where_params + [limit, (page - 1) * limit]).fetchall()
        total = conn.execute(
            "SELECT COUNT(*) FROM alerts a JOIN zones z ON a.zone_id = z.id" + where_sql,
            where_params,
        ).fetchone()[0]

    res = [{**r, "created_at": r["created_at"].isoformat()} for r in rows]
    return {
        "success": True,
        "data": res,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit,
        },
    }


@app.post("/api/v1/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int, req: AlertAckRequest, request: Request, user: dict = Depends(get_current_user)):
    with transaction() as conn:
        alert = _assert_alert_access(conn, user, alert_id)
        conn.execute(
            "UPDATE alerts SET status = 'ACKNOWLEDGED', note = %s, resolved_at = now() WHERE id = %s",
            (req.note, alert_id),
        )

    log_audit(
        user["id"],
        user["full_name"],
        user["role"],
        "ALERT_ACK",
        f"Xác nhận xử lý sự cố #{alert_id}",
        f"{alert['status']} -> ACKNOWLEDGED | {req.note}",
        farm_name=alert["farm_name"],
        zone_name=alert["zone_name"],
        device_name=alert["device_name"],
        ip_address=_client_ip(request),
        farm_id=alert["farm_id"],
        zone_id=alert["zone_id"],
        device_id=alert["device_id"],
        old_value={"status": alert["status"], "note": alert["note"]},
        new_value={"status": "ACKNOWLEDGED", "note": req.note},
    )
    return {"success": True, "message": "Đã xác nhận xử lý cảnh báo"}


# ==========================================
# 6. Reports & Analytics Module (SCR-06 | UC-12, G9)
# ==========================================
@app.get("/api/v1/reports/analytics")
def get_report_analytics(
    farm_id: Optional[int] = None,
    zone_id: Optional[int] = None,
    user: dict = Depends(get_current_user),
):
    with transaction() as conn:
        if farm_id is not None:
            _assert_farm_access(conn, user, farm_id)
        if zone_id is not None:
            z_farm = _assert_zone_access(conn, user, zone_id)
            if farm_id is not None and z_farm != farm_id:
                raise HTTPException(status_code=403, detail="Zone không thuộc nông trại được yêu cầu")
            zid = zone_id
        else:
            zid = _resolve_default_zone_id(conn, user, farm_id)

        rows = conn.execute(
            """
            SELECT to_char(recorded_at, 'YYYY-MM-DD HH24:00:00') AS hour_bucket,
                   AVG(value) FILTER (WHERE metric = 'TEMP') AS avg_temp,
                   AVG(value) FILTER (WHERE metric = 'HUMI') AS avg_humi,
                   AVG(value) FILTER (WHERE metric = 'SOIL') AS avg_soil
            FROM telemetry
            WHERE zone_id = %s
            GROUP BY hour_bucket
            ORDER BY hour_bucket DESC
            LIMIT 24
            """,
            (zid,),
        ).fetchall()

    series = []
    for r in reversed(rows):
        series.append(
            {
                "timestamp": r["hour_bucket"],
                "avg_temp": round(r["avg_temp"], 1) if r["avg_temp"] else 22.0,
                "avg_humi": round(r["avg_humi"], 1) if r["avg_humi"] else 70.0,
                "avg_soil": round(r["avg_soil"], 1) if r["avg_soil"] else 55.0,
                "pump_active_minutes": 20,
            }
        )

    return {
        "success": True,
        "data": {
            "summary": {
                "total_operational_hours": 168.0,
                "optimal_condition_rate": 96.2,
                "total_water_liters": 1420.0,
            },
            "series": series,
        },
    }


@app.get("/api/v1/reports/export")
def export_report(
    format: str = "csv",
    zone_id: Optional[int] = None,
    user: dict = Depends(get_current_user),
):
    with transaction() as conn:
        if zone_id is not None:
            _assert_zone_access(conn, user, zone_id)
            zid = zone_id
        else:
            zid = _resolve_default_zone_id(conn, user, None)

        rows = conn.execute(
            """
            SELECT recorded_at, metric, value FROM telemetry
            WHERE zone_id = %s
            ORDER BY recorded_at DESC, metric LIMIT 500
            """,
            (zid,),
        ).fetchall()

    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Timestamp", "Metric", "Value"])
        for r in rows:
            writer.writerow([r["recorded_at"].isoformat(), r["metric"], r["value"]])
        csv_bytes = output.getvalue().encode("utf-8-sig")
        return Response(
            content=csv_bytes,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="smartfarm_report.csv"'},
        )
    else:
        # Default fallback to CSV text
        return Response(
            content="Chức năng xuất định dạng nâng cao",
            media_type="text/plain",
        )


# ==========================================
# 7. Audit Log Module (SCR-07 | UC-05, G7)
# ==========================================
@app.get("/api/v1/audit-logs")
def get_audit_logs(
    farm_id: Optional[int] = None,
    zone_id: Optional[int] = None,
    user_id: Optional[int] = None,
    event_type: Optional[str] = None,
    from_ts: Optional[str] = Query(None, alias="from"),
    to_ts: Optional[str] = Query(None, alias="to"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=200),
    _admin: dict = Depends(require_admin),
):
    where_sql = " WHERE 1=1"
    where_params: List[Any] = []
    if farm_id is not None:
        where_sql += " AND farm_id = %s"
        where_params.append(farm_id)
    if zone_id is not None:
        where_sql += " AND zone_id = %s"
        where_params.append(zone_id)
    if user_id is not None:
        where_sql += " AND user_id = %s"
        where_params.append(user_id)
    if event_type:
        where_sql += " AND event_type = %s"
        where_params.append(event_type)
    if from_ts:
        where_sql += " AND timestamp >= %s"
        where_params.append(_parse_iso_datetime(from_ts, end_of_day=False))
    if to_ts:
        where_sql += " AND timestamp <= %s"
        where_params.append(_parse_iso_datetime(to_ts, end_of_day=True))

    query = (
        """
        SELECT id, timestamp, user_id, user_name, role, event_type,
               farm_name, zone_name, device_name, action, details, ip_address
        FROM audit_logs
        """
        + where_sql
        + " ORDER BY timestamp DESC, id DESC LIMIT %s OFFSET %s"
    )
    params = where_params + [limit, (page - 1) * limit]

    with transaction() as conn:
        rows = conn.execute(query, params).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM audit_logs" + where_sql, where_params).fetchone()[0]

    return {
        "success": True,
        "data": [{**r, "timestamp": r["timestamp"].isoformat()} for r in rows],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit,
        },
    }


@app.api_route("/api/v1/audit-logs", methods=["PUT", "PATCH", "DELETE"])
@app.api_route("/api/v1/audit-logs/{log_id}", methods=["PUT", "PATCH", "DELETE"])
def block_audit_log_mutation(_admin: dict = Depends(require_admin)):
    raise HTTPException(
        status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
        detail="Audit Log là bất biến (append-only), không cho phép sửa hoặc xóa",
    )


# ==========================================
# 8. User Management Module (SCR-08 | UC-02, UC-03, G8)
# ==========================================
@app.get("/api/v1/users")
def get_users(_admin: dict = Depends(require_admin)):
    with transaction() as conn:
        users = conn.execute(
            "SELECT id, email, full_name, role, is_active, created_at FROM users ORDER BY id"
        ).fetchall()
    # contracts/samples/api_users.json quy định is_active là 0/1
    data = [{**u, "is_active": int(u["is_active"]), "created_at": u["created_at"].isoformat()} for u in users]
    return {"success": True, "data": data}


@app.get("/api/v1/users/farms")
def get_users_farms(_admin: dict = Depends(require_admin)):
    with transaction() as conn:
        rows = conn.execute("SELECT user_id, farm_id FROM user_farms ORDER BY user_id, farm_id").fetchall()
    mapping: Dict[str, List[int]] = defaultdict(list)
    for r in rows:
        mapping[str(r["user_id"])].append(r["farm_id"])
    return {"success": True, "data": dict(mapping)}


@app.post("/api/v1/users")
def create_user(req: UserCreateRequest, request: Request, admin: dict = Depends(require_admin)):
    email = normalize_email(req.email)
    if not email:
        raise HTTPException(status_code=400, detail="Email không được để trống")
    full_name = req.full_name.strip()
    assigned_ids = list(dict.fromkeys(req.assigned_farm_ids or []))
    try:
        with transaction() as conn:
            exists = conn.execute("SELECT 1 FROM users WHERE lower(email) = %s", (email,)).fetchone()
            if exists:
                raise HTTPException(status_code=400, detail="Email đã tồn tại trong hệ thống")
            user_id = conn.execute(
                "INSERT INTO users (email, password_hash, full_name, role) VALUES (%s, %s, %s, %s) RETURNING id",
                (email, hash_password(req.password), full_name, req.role),
            ).fetchone()["id"]
            for fid in assigned_ids:
                conn.execute(
                    "INSERT INTO user_farms (user_id, farm_id) VALUES (%s, %s) ON CONFLICT (user_id, farm_id) DO NOTHING",
                    (user_id, fid),
                )
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=400, detail="Email đã tồn tại trong hệ thống")

    log_audit(
        admin["id"],
        admin["full_name"],
        admin["role"],
        "USER_MANAGEMENT",
        f"Tạo tài khoản #{user_id}",
        f"null -> {email} ({req.role}, farms={assigned_ids})",
        ip_address=_client_ip(request),
        old_value=None,
        new_value={
            "id": user_id,
            "email": email,
            "full_name": full_name,
            "role": req.role,
            "assigned_farm_ids": assigned_ids,
        },
    )
    return {"success": True, "data": {"id": user_id}, "message": "Tạo người dùng thành công"}


@app.put("/api/v1/users/{user_id}")
def update_user(
    user_id: int,
    req: UserUpdateRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    with transaction() as conn:
        existing = conn.execute("SELECT id, full_name, role FROM users WHERE id = %s", (user_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Người dùng không tồn tại")

        old_assigned = [
            r["farm_id"]
            for r in conn.execute(
                "SELECT farm_id FROM user_farms WHERE user_id = %s ORDER BY farm_id", (user_id,)
            ).fetchall()
        ]

        full_name = existing["full_name"]
        if req.full_name is not None:
            full_name = req.full_name.strip()
            if not full_name:
                raise HTTPException(status_code=400, detail="Họ và tên không được để trống")
        role = existing["role"]
        if req.role is not None:
            if req.role not in ("ADMIN", "OPERATOR"):
                raise HTTPException(status_code=400, detail="Vai trò không hợp lệ")
            role = req.role

        if full_name != existing["full_name"] or role != existing["role"]:
            conn.execute(
                "UPDATE users SET full_name = %s, role = %s WHERE id = %s",
                (full_name, role, user_id),
            )

        if req.assigned_farm_ids is not None:
            conn.execute("DELETE FROM user_farms WHERE user_id = %s", (user_id,))
            for fid in dict.fromkeys(req.assigned_farm_ids):
                conn.execute(
                    "INSERT INTO user_farms (user_id, farm_id) VALUES (%s, %s) ON CONFLICT (user_id, farm_id) DO NOTHING",
                    (user_id, fid),
                )

        assigned = [
            r["farm_id"]
            for r in conn.execute(
                "SELECT farm_id FROM user_farms WHERE user_id = %s ORDER BY farm_id", (user_id,)
            ).fetchall()
        ]

    diff_parts = []
    if full_name != existing["full_name"]:
        diff_parts.append(f"full_name: {existing['full_name']} -> {full_name}")
    if role != existing["role"]:
        diff_parts.append(f"role: {existing['role']} -> {role}")
    if assigned != old_assigned:
        diff_parts.append(f"assigned_farm_ids: {old_assigned} -> {assigned}")

    log_audit(
        admin["id"],
        admin["full_name"],
        admin["role"],
        "USER_MANAGEMENT",
        f"Cập nhật tài khoản #{user_id}",
        "; ".join(diff_parts) if diff_parts else "Không thay đổi",
        ip_address=_client_ip(request),
        old_value={
            "full_name": existing["full_name"],
            "role": existing["role"],
            "assigned_farm_ids": old_assigned,
        },
        new_value={
            "full_name": full_name,
            "role": role,
            "assigned_farm_ids": assigned,
        },
    )

    return {
        "success": True,
        "data": {"id": user_id, "assigned_farm_ids": assigned},
        "message": "Cập nhật người dùng thành công",
    }


# ==========================================
# 9. Farm & Zone Module (SCR-09 | UC-04, G2)
# ==========================================
@app.get("/api/v1/farms")
def get_farms(user: dict = Depends(get_current_user)):
    with transaction() as conn:
        if user["role"] == "ADMIN":
            farms = conn.execute("SELECT id, name, location, total_area, created_at FROM farms ORDER BY id").fetchall()
        else:
            farms = conn.execute(
                """
                SELECT f.id, f.name, f.location, f.total_area, f.created_at
                FROM farms f
                JOIN user_farms uf ON uf.farm_id = f.id
                WHERE uf.user_id = %s
                ORDER BY f.id
                """,
                (user["id"],),
            ).fetchall()
    return {"success": True, "data": [{**f, "created_at": f["created_at"].isoformat()} for f in farms]}


@app.post("/api/v1/farms")
def create_farm(req: FarmCreateRequest, request: Request, admin: dict = Depends(require_admin)):
    with transaction() as conn:
        fid = conn.execute(
            "INSERT INTO farms (name, location, total_area) VALUES (%s, %s, %s) RETURNING id",
            (req.name, req.location, req.total_area),
        ).fetchone()["id"]
    log_audit(
        admin["id"],
        admin["full_name"],
        admin["role"],
        "CONFIG_CHANGE",
        "Tạo nông trại mới",
        f"null -> Farm #{fid}: {req.name} ({req.location}, {req.total_area} m²)",
        farm_name=req.name,
        ip_address=_client_ip(request),
        farm_id=fid,
        old_value=None,
        new_value={
            "id": fid,
            "name": req.name,
            "location": req.location,
            "total_area": req.total_area,
        },
    )
    return {"success": True, "data": {"id": fid}, "message": "Tạo nông trại thành công"}


@app.get("/api/v1/farms/{farm_id}/zones")
def get_farm_zones(farm_id: int, user: dict = Depends(get_current_user)):
    with transaction() as conn:
        _assert_farm_access(conn, user, farm_id)
        zones = conn.execute(
            """
            SELECT z.id, z.farm_id, z.name, z.crop_type, z.area_m2, z.description,
                   COUNT(d.id) AS device_count
            FROM zones z
            LEFT JOIN devices d ON z.id = d.zone_id
            WHERE z.farm_id = %s
            GROUP BY z.id
            ORDER BY z.id
            """,
            (farm_id,),
        ).fetchall()
    return {"success": True, "data": [dict(z) for z in zones]}


@app.post("/api/v1/farms/{farm_id}/zones")
def create_zone(
    farm_id: int,
    req: ZoneCreateRequest,
    request: Request,
    admin: dict = Depends(require_admin),
):
    with transaction() as conn:
        farm_row = conn.execute("SELECT name FROM farms WHERE id = %s", (farm_id,)).fetchone()
        farm_name = farm_row["name"] if farm_row else None
        zid = conn.execute(
            """
            INSERT INTO zones (farm_id, name, crop_type, area_m2, description)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
            """,
            (farm_id, req.name, req.crop_type, req.area_m2, req.description),
        ).fetchone()["id"]
    log_audit(
        admin["id"],
        admin["full_name"],
        admin["role"],
        "CONFIG_CHANGE",
        "Tạo khu vực canh tác mới",
        f"null -> Zone #{zid}: {req.name} ({req.crop_type}, {req.area_m2} m²)",
        farm_name=farm_name,
        zone_name=req.name,
        ip_address=_client_ip(request),
        farm_id=farm_id,
        zone_id=zid,
        old_value=None,
        new_value={
            "id": zid,
            "farm_id": farm_id,
            "name": req.name,
            "crop_type": req.crop_type,
            "area_m2": req.area_m2,
            "description": req.description,
        },
    )
    return {"success": True, "data": {"id": zid}, "message": "Tạo khu vực canh tác thành công"}


# ==========================================
# 10. Device Inventory Module (SCR-10 | UC-13, G3)
# ==========================================
@app.get("/api/v1/devices")
def get_devices(
    farm_id: Optional[int] = None,
    zone_id: Optional[int] = None,
    type: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    query = """
    SELECT d.id, d.hardware_uid, d.name, d.type, d.metrics, d.zone_id, d.status, d.is_simulated, d.created_at
    FROM devices d
    JOIN zones z ON d.zone_id = z.id
    WHERE 1=1
    """
    params: List[Any] = []
    with transaction() as conn:
        if zone_id is not None:
            _assert_zone_access(conn, user, zone_id)
            query += " AND d.zone_id = %s"
            params.append(zone_id)
        if farm_id is not None:
            _assert_farm_access(conn, user, farm_id)
            query += " AND z.farm_id = %s"
            params.append(farm_id)
        if zone_id is None and farm_id is None and user["role"] == "OPERATOR":
            query += " AND z.farm_id IN (SELECT farm_id FROM user_farms WHERE user_id = %s)"
            params.append(user["id"])
        if type:
            query += " AND d.type = %s"
            params.append(type)

        rows = conn.execute(query + " ORDER BY d.id", params).fetchall()

    # contracts/samples/api_devices.json quy định is_simulated là 0/1
    data = [{**r, "is_simulated": int(r["is_simulated"]), "created_at": r["created_at"].isoformat()} for r in rows]
    return {"success": True, "data": data}


@app.post("/api/v1/devices")
def create_device(req: DeviceCreateRequest, request: Request, admin: dict = Depends(require_admin)):
    try:
        with transaction() as conn:
            zone_ctx = conn.execute(
                """
                SELECT z.name AS zone_name, z.farm_id, f.name AS farm_name
                FROM zones z
                JOIN farms f ON f.id = z.farm_id
                WHERE z.id = %s
                """,
                (req.zone_id,),
            ).fetchone()
            dev_id = conn.execute(
                """
                INSERT INTO devices (hardware_uid, name, type, metrics, zone_id, is_simulated)
                VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
                """,
                (req.hardware_uid, req.name, req.type, Jsonb(req.metrics), req.zone_id, req.is_simulated),
            ).fetchone()["id"]
            if req.type == "ACTUATOR":
                conn.execute("INSERT INTO actuator_states (device_id) VALUES (%s)", (dev_id,))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=400, detail="Không thể tạo thiết bị: mã phần cứng đã tồn tại")

    log_audit(
        admin["id"],
        admin["full_name"],
        admin["role"],
        "CONFIG_CHANGE",
        "Đăng ký thiết bị mới",
        f"null -> Device #{dev_id}: {req.name} ({req.hardware_uid}, {req.type})",
        farm_name=zone_ctx["farm_name"] if zone_ctx else None,
        zone_name=zone_ctx["zone_name"] if zone_ctx else None,
        device_name=req.name,
        ip_address=_client_ip(request),
        farm_id=zone_ctx["farm_id"] if zone_ctx else None,
        zone_id=req.zone_id,
        device_id=dev_id,
        old_value=None,
        new_value={
            "id": dev_id,
            "hardware_uid": req.hardware_uid,
            "name": req.name,
            "type": req.type,
            "metrics": req.metrics,
            "zone_id": req.zone_id,
            "is_simulated": req.is_simulated,
        },
    )
    return {"success": True, "data": {"id": dev_id}, "message": "Đăng ký thiết bị thành công"}



_DIST_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")
if os.path.isdir(_DIST_DIR):
    _ASSETS_DIR = os.path.join(_DIST_DIR, "assets")
    if os.path.isdir(_ASSETS_DIR):
        app.mount("/assets", StaticFiles(directory=_ASSETS_DIR), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = os.path.join(_DIST_DIR, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(_DIST_DIR, "index.html"))
