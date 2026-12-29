import asyncio
import csv
import datetime
import io
import json
import os
import time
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

from backend.database import close_pool, hash_password, init_db, log_audit, transaction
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
@app.post("/api/v1/auth/login")
def login(req: LoginRequest):
    with transaction() as conn:
        user = conn.execute(
            "SELECT id, email, full_name, role, is_active FROM users WHERE email = %s AND password_hash = %s",
            (req.email, hash_password(req.password)),
        ).fetchone()

    if not user:
        raise HTTPException(status_code=401, detail="Email hoặc mật khẩu không chính xác")
    if not user["is_active"]:
        raise HTTPException(status_code=403, detail="Tài khoản đã bị vô hiệu hóa")

    log_audit(
        user["id"],
        user["full_name"],
        user["role"],
        "LOGIN",
        "Đăng nhập hệ thống",
        f"Đăng nhập thành công từ {user['email']}",
    )

    return {
        "success": True,
        "data": {
            "access_token": f"token-{user['id']}-{hash_password(user['email'])[:12]}",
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
def get_me():
    # Return default admin for prototype
    with transaction() as conn:
        user = conn.execute("SELECT id, email, full_name, role FROM users ORDER BY id LIMIT 1").fetchone()
    return {
        "success": True,
        "data": {
            "id": user["id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"],
        },
    }


def require_admin(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Chưa xác thực")
    token = authorization.split(" ", 1)[1]
    parts = token.split("-")
    if len(parts) < 3 or parts[0] != "token" or not parts[1].isdecimal():
        raise HTTPException(status_code=401, detail="Token không hợp lệ")
    with transaction() as conn:
        user = conn.execute(
            "SELECT id, email, full_name, role, is_active FROM users WHERE id = %s", (int(parts[1]),)
        ).fetchone()
    if not user or not user["is_active"]:
        raise HTTPException(status_code=401, detail="Tài khoản không hợp lệ")
    if user["role"] != "ADMIN":
        raise HTTPException(status_code=403, detail="Chỉ Quản trị viên (ADMIN) mới có quyền thực hiện")
    return user


@app.post("/api/v1/auth/logout")
def logout():
    return {"success": True, "message": "Đăng xuất thành công"}


# ==========================================
# 2. Live Dashboard Module (SCR-02 | UC-06, G1, G3)
# ==========================================
@app.get("/api/v1/dashboard/summary")
def get_dashboard_summary(farm_id: Optional[int] = Query(None)):
    with transaction() as conn:
        if not farm_id:
            farm = conn.execute("SELECT id, name FROM farms ORDER BY id LIMIT 1").fetchone()
            farm_id = farm["id"] if farm else 1
            farm_name = farm["name"] if farm else "Trang trại mẫu"
        else:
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
def get_latest_telemetry(zone_id: int):
    metrics_res = {}
    with transaction() as conn:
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
def get_telemetry_history(zone_id: int, metric: str = "SOIL", range: str = "24h"):
    with transaction() as conn:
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
async def stream_telemetry(zone_id: int):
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
def get_zone_actuators(zone_id: int):
    with transaction() as conn:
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
def control_device(device_id: int, req: ControlRequest):
    if req.action not in ["ON", "OFF"]:
        raise HTTPException(status_code=400, detail="Action must be ON or OFF")

    now = datetime.datetime.now(datetime.timezone.utc)
    with transaction() as conn:
        dev = conn.execute(
            "SELECT id, name, zone_id, metrics, is_simulated FROM devices WHERE id = %s",
            (device_id,),
        ).fetchone()
        if not dev:
            raise HTTPException(status_code=404, detail="Thiết bị không tồn tại")
        conn.execute(
            "UPDATE actuator_states SET state = %s, mode = 'MANUAL', last_action_at = %s WHERE device_id = %s",
            (req.action, now, device_id),
        )

    if not dev["is_simulated"] and dev["metrics"]:
        mqtt_bridge.publish_actuator_command(dev["metrics"][0], req.action)

    log_audit(
        1,
        "Quản Trị Viên (Owner)",
        "ADMIN",
        "DEVICE_CONTROL",
        f"Điều khiển {dev['name']}: {req.action}",
        f"Lệnh chuyển sang {req.action} (Thủ công) qua Dashboard Web",
        device_name=dev["name"],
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
def get_zone_thresholds(zone_id: int):
    with transaction() as conn:
        rows = conn.execute(
            """
            SELECT id, zone_id, metric, warning_min, warning_max, danger_min, danger_max, auto_actions
            FROM thresholds WHERE zone_id = %s ORDER BY metric
            """,
            (zone_id,),
        ).fetchall()
    return {"success": True, "data": [dict(r) for r in rows]}


@app.put("/api/v1/zones/{zone_id}/thresholds")
def update_zone_thresholds(zone_id: int, req: UpdateThresholdsRequest):
    with transaction() as conn:
        for item in req.thresholds:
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
                    Jsonb(item.auto_actions or []),
                ),
            )

    log_audit(
        1,
        "Quản Trị Viên (Owner)",
        "ADMIN",
        "CONFIG_CHANGE",
        "Cập nhật ngưỡng an toàn",
        f"Zone {zone_id}: Cập nhật {len(req.thresholds)} cấu hình ngưỡng",
    )
    return {"success": True, "message": "Đã áp dụng cấu hình ngưỡng mới thành công"}


@app.get("/api/v1/zones/{zone_id}/schedules")
def get_zone_schedules(zone_id: int):
    with transaction() as conn:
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
def create_schedule(zone_id: int, req: ScheduleCreateRequest):
    with transaction() as conn:
        device = conn.execute(
            "SELECT id FROM devices WHERE id = %s AND zone_id = %s", (req.device_id, zone_id)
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
    return {"success": True, "data": {"id": sched_id}, "message": "Tạo lịch trình thành công"}


@app.delete("/api/v1/schedules/{schedule_id}")
def delete_schedule(schedule_id: int):
    with transaction() as conn:
        conn.execute("DELETE FROM schedules WHERE id = %s", (schedule_id,))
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
):
    query = """
    SELECT a.id, z.farm_id, a.zone_id, z.name AS zone_name, a.device_id,
           a.metric, a.severity, a.message, a.status, a.note, a.created_at
    FROM alerts a
    JOIN zones z ON a.zone_id = z.id
    WHERE 1=1
    """
    params = []
    if farm_id:
        query += " AND z.farm_id = %s"
        params.append(farm_id)
    if status:
        query += " AND a.status = %s"
        params.append(status)

    query += " ORDER BY a.created_at DESC, a.id DESC LIMIT %s OFFSET %s"
    params.extend([limit, (page - 1) * limit])

    with transaction() as conn:
        rows = conn.execute(query, params).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]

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
def acknowledge_alert(alert_id: int, req: AlertAckRequest):
    with transaction() as conn:
        conn.execute(
            "UPDATE alerts SET status = 'ACKNOWLEDGED', note = %s, resolved_at = now() WHERE id = %s",
            (req.note, alert_id),
        )

    log_audit(
        1,
        "Quản Trị Viên (Owner)",
        "ADMIN",
        "ALERT_ACK",
        f"Xác nhận xử lý sự cố #{alert_id}",
        req.note,
    )
    return {"success": True, "message": "Đã xác nhận xử lý cảnh báo"}


# ==========================================
# 6. Reports & Analytics Module (SCR-06 | UC-12, G9)
# ==========================================
@app.get("/api/v1/reports/analytics")
def get_report_analytics(farm_id: Optional[int] = None, zone_id: Optional[int] = None):
    zid = zone_id if zone_id else 1
    with transaction() as conn:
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
def export_report(format: str = "csv", zone_id: Optional[int] = 1):
    with transaction() as conn:
        rows = conn.execute(
            """
            SELECT recorded_at, metric, value FROM telemetry
            WHERE zone_id = %s
            ORDER BY recorded_at DESC, metric LIMIT 500
            """,
            (zone_id,),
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
    page: int = 1,
    limit: int = 20,
    event_type: Optional[str] = None,
):
    query = """
    SELECT id, timestamp, user_id, user_name, role, event_type,
           farm_name, zone_name, device_name, action, details, ip_address
    FROM audit_logs WHERE 1=1
    """
    params = []
    if event_type:
        query += " AND event_type = %s"
        params.append(event_type)

    query += " ORDER BY timestamp DESC, id DESC LIMIT %s OFFSET %s"
    params.extend([limit, (page - 1) * limit])

    with transaction() as conn:
        rows = conn.execute(query, params).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]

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


# ==========================================
# 8. User Management Module (SCR-08 | UC-02, UC-03, G8)
# ==========================================
@app.get("/api/v1/users")
def get_users():
    with transaction() as conn:
        users = conn.execute(
            "SELECT id, email, full_name, role, is_active, created_at FROM users ORDER BY id"
        ).fetchall()
    # contracts/samples/api_users.json quy định is_active là 0/1
    data = [{**u, "is_active": int(u["is_active"]), "created_at": u["created_at"].isoformat()} for u in users]
    return {"success": True, "data": data}


@app.post("/api/v1/users")
def create_user(req: UserCreateRequest, _admin: dict = Depends(require_admin)):
    try:
        with transaction() as conn:
            user_id = conn.execute(
                "INSERT INTO users (email, password_hash, full_name, role) VALUES (%s, %s, %s, %s) RETURNING id",
                (req.email, hash_password(req.password), req.full_name, req.role),
            ).fetchone()["id"]
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=400, detail="Email đã tồn tại trong hệ thống")

    return {"success": True, "data": {"id": user_id}, "message": "Tạo người dùng thành công"}


# ==========================================
# 9. Farm & Zone Module (SCR-09 | UC-04, G2)
# ==========================================
@app.get("/api/v1/farms")
def get_farms():
    with transaction() as conn:
        farms = conn.execute("SELECT id, name, location, total_area, created_at FROM farms ORDER BY id").fetchall()
    return {"success": True, "data": [{**f, "created_at": f["created_at"].isoformat()} for f in farms]}


@app.post("/api/v1/farms")
def create_farm(req: FarmCreateRequest):
    with transaction() as conn:
        fid = conn.execute(
            "INSERT INTO farms (name, location, total_area) VALUES (%s, %s, %s) RETURNING id",
            (req.name, req.location, req.total_area),
        ).fetchone()["id"]
    log_audit(
        1,
        "Quản Trị Viên (Owner)",
        "ADMIN",
        "CONFIG_CHANGE",
        "Tạo nông trại mới",
        f"Farm #{fid}: {req.name} ({req.location}, {req.total_area} m²)",
        farm_name=req.name,
    )
    return {"success": True, "data": {"id": fid}, "message": "Tạo nông trại thành công"}


@app.get("/api/v1/farms/{farm_id}/zones")
def get_farm_zones(farm_id: int):
    with transaction() as conn:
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
def create_zone(farm_id: int, req: ZoneCreateRequest):
    with transaction() as conn:
        zid = conn.execute(
            """
            INSERT INTO zones (farm_id, name, crop_type, area_m2, description)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
            """,
            (farm_id, req.name, req.crop_type, req.area_m2, req.description),
        ).fetchone()["id"]
    return {"success": True, "data": {"id": zid}, "message": "Tạo khu vực canh tác thành công"}


# ==========================================
# 10. Device Inventory Module (SCR-10 | UC-13, G3)
# ==========================================
@app.get("/api/v1/devices")
def get_devices(zone_id: Optional[int] = None, type: Optional[str] = None):
    query = """
    SELECT id, hardware_uid, name, type, metrics, zone_id, status, is_simulated, created_at
    FROM devices WHERE 1=1
    """
    params = []
    if zone_id:
        query += " AND zone_id = %s"
        params.append(zone_id)
    if type:
        query += " AND type = %s"
        params.append(type)

    with transaction() as conn:
        rows = conn.execute(query + " ORDER BY id", params).fetchall()

    # contracts/samples/api_devices.json quy định is_simulated là 0/1
    data = [{**r, "is_simulated": int(r["is_simulated"]), "created_at": r["created_at"].isoformat()} for r in rows]
    return {"success": True, "data": data}


@app.post("/api/v1/devices")
def create_device(req: DeviceCreateRequest):
    try:
        with transaction() as conn:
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
