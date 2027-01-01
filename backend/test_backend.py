import asyncio
import datetime
import hashlib
import uuid
import psycopg
import pytest
from starlette.testclient import TestClient
from backend.main import app
from backend.database import get_db, hash_password, init_db, transaction, verify_password
from backend.mqtt_bridge import BackendMqttBridge
from backend.simulator import simulator

client = TestClient(app)


def _login_headers(email: str, password: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['data']['access_token']}"}


# ==========================================
# 1. Tests ban đầu (giữ nguyên ý nghĩa 6 case cũ)
# ==========================================
def test_auth_login_success():
    res = client.post("/api/v1/auth/login", json={"email": "admin@smartfarm.vn", "password": "admin123"})
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["data"]["user"]["role"] == "ADMIN"


def test_auth_login_invalid_password_returns_401():
    res = client.post("/api/v1/auth/login", json={"email": "admin@smartfarm.vn", "password": "wrong-password"})
    assert res.status_code == 401


def test_dashboard_summary():
    headers = _login_headers("admin@smartfarm.vn", "admin123")
    res = client.get("/api/v1/dashboard/summary", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["data"]["total_zones"] >= 1
    assert data["data"]["total_devices"] >= 1


def test_zones_telemetry_latest():
    headers = _login_headers("admin@smartfarm.vn", "admin123")
    res = client.get("/api/v1/zones/1/telemetry/latest", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "TEMP" in data["data"]["metrics"]
    assert "SOIL" in data["data"]["metrics"]


def test_device_control():
    headers = _login_headers("admin@smartfarm.vn", "admin123")
    # Find an actuator
    res = client.get("/api/v1/zones/1/actuators", headers=headers)
    assert res.status_code == 200
    actuators = res.json()["data"]
    assert len(actuators) > 0
    dev_id = actuators[0]["device_id"]

    # Control ON
    res_ctrl = client.post(f"/api/v1/devices/{dev_id}/control", json={"action": "ON"}, headers=headers)
    assert res_ctrl.status_code == 200
    assert res_ctrl.json()["data"]["new_state"] == "ON"


def test_alerts_and_audit():
    headers = _login_headers("admin@smartfarm.vn", "admin123")
    # Alerts
    res = client.get("/api/v1/alerts", headers=headers)
    assert res.status_code == 200
    assert res.json()["success"] is True

    # Audit logs
    res_audit = client.get("/api/v1/audit-logs", headers=headers)
    assert res_audit.status_code == 200
    assert len(res_audit.json()["data"]) > 0


def test_reports_analytics():
    headers = _login_headers("admin@smartfarm.vn", "admin123")
    res = client.get("/api/v1/reports/analytics?zone_id=1", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "summary" in data["data"]
    assert len(data["data"]["series"]) > 0


# ==========================================
# 2. Logic chưa được test (FR-BE-05, FR-BE-09)
# ==========================================
def test_FR_BE_05_simulator_auto_action_below_danger_min():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE actuator_states SET state = 'OFF', mode = 'AUTO' WHERE device_id = 4")
    cursor.execute("UPDATE thresholds SET danger_min = 70.0, warning_min = 70.0 WHERE zone_id = 1 AND metric = 'SOIL'")
    conn.commit()
    conn.close()

    asyncio.run(simulator._generate_step())

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT state FROM actuator_states WHERE device_id = 4")
    state = cursor.fetchone()["state"]
    cursor.execute("UPDATE thresholds SET danger_min = 30.0, warning_min = 45.0 WHERE zone_id = 1 AND metric = 'SOIL'")
    conn.commit()
    conn.close()

    assert state == "ON"


def test_FR_BE_05_simulator_safe_range_preserves_actuator():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE actuator_states SET state = 'OFF', mode = 'AUTO' WHERE device_id = 4")
    cursor.execute("UPDATE thresholds SET danger_min = 30.0, danger_max = 85.0 WHERE zone_id = 1 AND metric = 'SOIL'")
    conn.commit()
    conn.close()

    asyncio.run(simulator._generate_step())

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT state FROM actuator_states WHERE device_id = 4")
    state = cursor.fetchone()["state"]
    conn.close()

    assert state == "OFF"


def test_FR_BE_09_rbac_admin_can_create_user():
    import uuid
    res_login = client.post("/api/v1/auth/login", json={"email": "admin@smartfarm.vn", "password": "admin123"})
    token = res_login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    unique_email = f"new_operator_{uuid.uuid4().hex[:6]}@smartfarm.vn"
    res = client.post(
        "/api/v1/users",
        json={
            "email": unique_email,
            "full_name": "Nhân Viên Mới",
            "password": "password123",
            "role": "OPERATOR",
        },
        headers=headers,
    )
    assert res.status_code == 200


def test_FR_BE_09_rbac_operator_cannot_create_user():
    res_login = client.post("/api/v1/auth/login", json={"email": "operator@smartfarm.vn", "password": "operator123"})
    token = res_login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.post(
        "/api/v1/users",
        json={
            "email": "illegal_user@smartfarm.vn",
            "full_name": "Illegal User",
            "password": "password123",
            "role": "OPERATOR",
        },
        headers=headers,
    )
    assert res.status_code == 403


def test_FR_BE_10_rbac_operator_cannot_delete_zone():
    res_login = client.post("/api/v1/auth/login", json={"email": "operator@smartfarm.vn", "password": "operator123"})
    token = res_login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.delete("/api/v1/zones/1", headers=headers)
    assert res.status_code == 403


def test_rate_limit_and_security_headers():
    ip_headers = {"X-Forwarded-For": "198.51.100.77"}
    for _ in range(5):
        r = client.post("/api/v1/auth/login", json={"email": "a@b.c", "password": "x"}, headers=ip_headers)
        assert r.status_code == 401
        assert r.headers.get("X-Content-Type-Options") == "nosniff"
        assert r.headers.get("X-Frame-Options") == "DENY"
    r6 = client.post("/api/v1/auth/login", json={"email": "a@b.c", "password": "x"}, headers=ip_headers)
    assert r6.status_code == 429


def test_create_farm():
    headers = _login_headers("admin@smartfarm.vn", "admin123")
    res = client.post(
        "/api/v1/farms",
        json={"name": "Nông trại Test Phase 3", "location": "Đà Lạt", "total_area": 2500.0},
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["data"]["id"] >= 2

    farms_res = client.get("/api/v1/farms", headers=headers)
    assert farms_res.status_code == 200
    assert any(f["name"] == "Nông trại Test Phase 3" for f in farms_res.json()["data"])


def test_update_zone_thresholds():
    headers = _login_headers("admin@smartfarm.vn", "admin123")
    payload = {
        "thresholds": [
            {
                "metric": "SOIL",
                "warning_min": 38.0,
                "warning_max": 78.0,
                "danger_min": 25.0,
                "danger_max": 88.0,
                "auto_actions": [
                    {
                        "trigger": "BELOW_DANGER_MIN",
                        "target_device_id": 4,
                        "target_metric": "PUMP",
                        "action": "ON",
                    }
                ],
            }
        ]
    }
    res = client.put("/api/v1/zones/1/thresholds", json=payload, headers=headers)
    assert res.status_code == 200
    assert res.json()["success"] is True

    get_res = client.get("/api/v1/zones/1/thresholds", headers=headers)
    assert get_res.status_code == 200
    soil = next(t for t in get_res.json()["data"] if t["metric"] == "SOIL")
    assert soil["warning_min"] == 38.0
    assert soil["danger_min"] == 25.0
    assert soil["auto_actions"][0]["target_device_id"] == 4
    assert soil["auto_actions"][0]["target_metric"] == "PUMP"


def test_FR_BE_05_simulator_light_percent_range():
    headers = _login_headers("admin@smartfarm.vn", "admin123")
    hist_res = client.get("/api/v1/zones/1/telemetry/history?metric=LIGHT&range=24h", headers=headers)
    assert hist_res.status_code == 200
    hist_values = [item["value"] for item in hist_res.json()["data"]]
    assert hist_values
    assert all(0.0 <= v <= 100.0 for v in hist_values)

    asyncio.run(simulator._generate_step())

    latest_res = client.get("/api/v1/zones/1/telemetry/latest", headers=headers)
    assert latest_res.status_code == 200
    light = latest_res.json()["data"]["metrics"]["LIGHT"]
    assert light["unit"] == "%"
    assert 0.0 <= light["value"] <= 100.0


# ==========================================
# 3. Task 1.3 Auth Security & Farm-Scoped RBAC
# ==========================================
def test_NFR_04_password_scrypt_and_legacy_rehash():
    h1 = hash_password("secret123")
    h2 = hash_password("secret123")
    assert h1.startswith("scrypt$")
    assert h1 != h2
    assert verify_password("secret123", h1) is True
    assert verify_password("wrong", h1) is False

    legacy_sha256 = hashlib.sha256(b"legacy123").hexdigest()
    email = f"legacy_{uuid.uuid4().hex[:6]}@smartfarm.vn"
    with transaction() as conn:
        conn.execute(
            "INSERT INTO users (email, password_hash, full_name, role) VALUES (%s, %s, 'Legacy User', 'OPERATOR')",
            (email, legacy_sha256),
        )

    res = client.post("/api/v1/auth/login", json={"email": email, "password": "legacy123"})
    assert res.status_code == 200
    with transaction() as conn:
        upgraded = conn.execute("SELECT password_hash FROM users WHERE email = %s", (email,)).fetchone()["password_hash"]
    assert upgraded.startswith("scrypt$")
    assert verify_password("legacy123", upgraded) is True


def test_FR_BE_09_email_normalized_lowercase():
    admin = _login_headers("  Admin@SmartFarm.VN ", "admin123")
    mixed_email = f"  MixedCase_{uuid.uuid4().hex[:6]}@SmartFarm.VN  "
    res = client.post(
        "/api/v1/users",
        json={"email": mixed_email, "full_name": "Case Test", "password": "password123", "role": "OPERATOR"},
        headers=admin,
    )
    assert res.status_code == 200
    expected = mixed_email.strip().lower()
    with transaction() as conn:
        stored = conn.execute("SELECT email FROM users WHERE id = %s", (res.json()["data"]["id"],)).fetchone()["email"]
    assert stored == expected

    dup = client.post(
        "/api/v1/users",
        json={"email": expected.upper(), "full_name": "Dup", "password": "password123", "role": "OPERATOR"},
        headers=admin,
    )
    assert dup.status_code == 400


def test_NFR_04_session_ttl_24h_and_expiry_401():
    headers = _login_headers("admin@smartfarm.vn", "admin123")
    token = headers["Authorization"].split(" ", 1)[1]
    with transaction() as conn:
        row = conn.execute(
            """
            SELECT (expires_at > created_at AND expires_at <= created_at + INTERVAL '24 hours') AS valid_ttl
            FROM sessions WHERE id = %s
            """,
            (token,),
        ).fetchone()
    assert row["valid_ttl"] is True

    with transaction() as conn:
        conn.execute(
            "UPDATE sessions SET created_at = now() - INTERVAL '25 hours', expires_at = now() - INTERVAL '1 hour' WHERE id = %s",
            (token,),
        )
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.get("/api/v1/farms", headers=headers).status_code == 401


def test_NFR_04_logout_revokes_session_401():
    headers = _login_headers("operator@smartfarm.vn", "operator123")
    token = headers["Authorization"].split(" ", 1)[1]
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    res = client.post("/api/v1/auth/logout", headers=headers)
    assert res.status_code == 200
    with transaction() as conn:
        revoked_at = conn.execute("SELECT revoked_at FROM sessions WHERE id = %s", (token,)).fetchone()["revoked_at"]
    assert revoked_at is not None

    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.get("/api/v1/farms", headers=headers).status_code == 401


def test_NFR_04_unauthenticated_requests_return_401():
    cases = [
        ("GET", "/api/v1/auth/me", None),
        ("PUT", "/api/v1/auth/me", {"full_name": "Anon"}),
        ("POST", "/api/v1/auth/logout", None),
        ("GET", "/api/v1/farms", None),
        ("GET", "/api/v1/dashboard/summary", None),
        ("GET", "/api/v1/zones/1/telemetry/latest", None),
        ("GET", "/api/v1/zones/1/telemetry/stream", None),
        ("POST", "/api/v1/devices/4/control", {"action": "ON"}),
        ("GET", "/api/v1/alerts", None),
        ("GET", "/api/v1/reports/analytics", None),
        ("GET", "/api/v1/reports/export?format=csv&zone_id=1", None),
        ("GET", "/api/v1/audit-logs", None),
        ("GET", "/api/v1/users", None),
        ("GET", "/api/v1/users/farms", None),
    ]
    for method, url, body in cases:
        res = client.request(method, url, json=body)
        assert res.status_code == 401, f"{method} {url} expected 401, got {res.status_code}"


def test_FR_BE_09_profile_update_and_password_change():
    op_headers = _login_headers("operator@smartfarm.vn", "operator123")
    bad = client.put(
        "/api/v1/auth/me",
        json={"current_password": "wrong", "new_password": "newpassword123"},
        headers=op_headers,
    )
    assert bad.status_code == 400

    res = client.put(
        "/api/v1/auth/me",
        json={
            "full_name": "Trần Kỹ Thuật (Đã cập nhật)",
            "current_password": "operator123",
            "new_password": "newpassword123",
        },
        headers=op_headers,
    )
    assert res.status_code == 200
    assert res.json()["data"]["full_name"] == "Trần Kỹ Thuật (Đã cập nhật)"

    me = client.get("/api/v1/auth/me", headers=op_headers)
    assert me.status_code == 200
    assert me.json()["data"]["full_name"] == "Trần Kỹ Thuật (Đã cập nhật)"

    assert client.post("/api/v1/auth/login", json={"email": "operator@smartfarm.vn", "password": "operator123"}).status_code == 401
    relogin = client.post("/api/v1/auth/login", json={"email": "operator@smartfarm.vn", "password": "newpassword123"})
    assert relogin.status_code == 200


def test_FR_BE_09_seed_operator_user_farms_idempotent():
    with transaction() as conn:
        op_id = conn.execute("SELECT id FROM users WHERE email = 'operator@smartfarm.vn'").fetchone()["id"]
        farms = [r["farm_id"] for r in conn.execute("SELECT farm_id FROM user_farms WHERE user_id = %s", (op_id,)).fetchall()]
    assert farms == [1]

    with transaction() as conn:
        conn.execute("DELETE FROM user_farms WHERE user_id = %s", (op_id,))
    init_db()
    with transaction() as conn:
        backfilled = [r["farm_id"] for r in conn.execute("SELECT farm_id FROM user_farms WHERE user_id = %s", (op_id,)).fetchall()]
    assert backfilled == [1]


def test_FR_BE_09_rbac_farm_isolation_and_assignment():
    admin = _login_headers("admin@smartfarm.vn", "admin123")

    # Tạo Farm 2 + Zone + Actuator + Alert để kiểm tra chặn chéo Farm
    farm2_id = client.post(
        "/api/v1/farms",
        json={"name": "Farm 2", "location": "Cần Thơ", "total_area": 800.0},
        headers=admin,
    ).json()["data"]["id"]
    zone2_id = client.post(
        f"/api/v1/farms/{farm2_id}/zones",
        json={"name": "Khu F2", "crop_type": "Dưa lưới", "area_m2": 200.0},
        headers=admin,
    ).json()["data"]["id"]
    pump2_id = client.post(
        "/api/v1/devices",
        json={"hardware_uid": "PUMP-F2-01", "name": "Bơm F2", "type": "ACTUATOR", "metrics": ["PUMP"], "zone_id": zone2_id},
        headers=admin,
    ).json()["data"]["id"]
    with transaction() as conn:
        alert2_id = conn.execute(
            "INSERT INTO alerts (zone_id, device_id, metric, severity, message) VALUES (%s, %s, 'TEMP', 'WARNING', 'Alert F2') RETURNING id",
            (zone2_id, pump2_id),
        ).fetchone()["id"]
        op_id = conn.execute("SELECT id FROM users WHERE email = 'operator@smartfarm.vn'").fetchone()["id"]

    op = _login_headers("operator@smartfarm.vn", "operator123")

    # Farm 1: Operator được phép xem/điều khiển/ack
    assert [f["id"] for f in client.get("/api/v1/farms", headers=op).json()["data"]] == [1]
    assert client.get("/api/v1/dashboard/summary?farm_id=1", headers=op).status_code == 200
    assert client.get("/api/v1/farms/1/zones", headers=op).status_code == 200
    assert client.get("/api/v1/zones/1/telemetry/latest", headers=op).status_code == 200
    assert client.get("/api/v1/zones/1/telemetry/history?metric=SOIL", headers=op).status_code == 200
    assert client.get("/api/v1/zones/1/actuators", headers=op).status_code == 200
    assert client.post("/api/v1/devices/4/control", json={"action": "ON"}, headers=op).status_code == 200
    assert client.get("/api/v1/zones/1/thresholds", headers=op).status_code == 200
    assert client.get("/api/v1/zones/1/schedules", headers=op).status_code == 200
    alerts_f1 = client.get("/api/v1/alerts", headers=op)
    assert alerts_f1.status_code == 200
    assert all(a["farm_id"] == 1 for a in alerts_f1.json()["data"])
    assert alerts_f1.json()["pagination"]["total"] == len(alerts_f1.json()["data"])
    assert client.post("/api/v1/alerts/1/acknowledge", json={"note": "op ack"}, headers=op).status_code == 200
    assert client.get("/api/v1/reports/analytics?farm_id=1&zone_id=1", headers=op).status_code == 200
    assert client.get("/api/v1/reports/export?format=csv&zone_id=1", headers=op).status_code == 200
    assert all(d["zone_id"] != zone2_id for d in client.get("/api/v1/devices", headers=op).json()["data"])

    # Audit log ghi đúng tác nhân Operator (không hardcode Admin)
    audit_rows = client.get("/api/v1/audit-logs", headers=admin).json()["data"]
    assert any(r["event_type"] == "DEVICE_CONTROL" and r["role"] == "OPERATOR" and r["user_id"] == op_id for r in audit_rows)
    assert any(r["event_type"] == "ALERT_ACK" and r["role"] == "OPERATOR" and r["user_id"] == op_id for r in audit_rows)

    # Farm 2: Operator bị chặn chéo Farm (403)
    cross_farm_cases = [
        ("GET", f"/api/v1/dashboard/summary?farm_id={farm2_id}", None),
        ("GET", f"/api/v1/farms/{farm2_id}/zones", None),
        ("GET", f"/api/v1/zones/{zone2_id}/telemetry/latest", None),
        ("GET", f"/api/v1/zones/{zone2_id}/telemetry/history?metric=TEMP", None),
        ("GET", f"/api/v1/zones/{zone2_id}/telemetry/stream", None),
        ("GET", f"/api/v1/zones/{zone2_id}/actuators", None),
        ("POST", f"/api/v1/devices/{pump2_id}/control", {"action": "ON"}),
        ("GET", f"/api/v1/zones/{zone2_id}/thresholds", None),
        ("GET", f"/api/v1/zones/{zone2_id}/schedules", None),
        ("GET", f"/api/v1/alerts?farm_id={farm2_id}", None),
        ("POST", f"/api/v1/alerts/{alert2_id}/acknowledge", {"note": "x"}),
        ("GET", f"/api/v1/reports/analytics?farm_id={farm2_id}&zone_id={zone2_id}", None),
        ("GET", f"/api/v1/reports/export?format=csv&zone_id={zone2_id}", None),
        ("GET", f"/api/v1/devices?farm_id={farm2_id}", None),
        ("GET", f"/api/v1/devices?zone_id={zone2_id}", None),
    ]
    for method, url, body in cross_farm_cases:
        res = client.request(method, url, json=body, headers=op)
        assert res.status_code == 403, f"Cross-farm {method} {url} expected 403, got {res.status_code}"

    # Endpoint quản trị: Operator bị chặn (403)
    admin_only_cases = [
        ("GET", "/api/v1/users", None),
        ("GET", "/api/v1/users/farms", None),
        ("PUT", f"/api/v1/users/{op_id}", {"assigned_farm_ids": [1, farm2_id]}),
        ("GET", "/api/v1/audit-logs", None),
        ("POST", "/api/v1/farms", {"name": "X", "location": "Y", "total_area": 10.0}),
        ("POST", "/api/v1/farms/1/zones", {"name": "X", "crop_type": "Y", "area_m2": 10.0}),
        ("POST", "/api/v1/devices", {"hardware_uid": "BAD-1", "name": "D", "type": "SENSOR", "metrics": ["TEMP"], "zone_id": 1}),
        ("PUT", "/api/v1/zones/1/thresholds", {"thresholds": [{"metric": "SOIL", "warning_min": 40, "warning_max": 70, "danger_min": 20, "danger_max": 90}]}),
        ("POST", "/api/v1/zones/1/schedules", {"device_id": 4, "start_time": "08:00", "duration_minutes": 5, "days_of_week": [1]}),
        ("DELETE", "/api/v1/schedules/1", None),
    ]
    for method, url, body in admin_only_cases:
        res = client.request(method, url, json=body, headers=op)
        assert res.status_code == 403, f"Admin-only {method} {url} expected 403, got {res.status_code}"

    # Admin gán thêm Farm 2 cho Operator -> truy cập được Farm 2
    assign = client.put(f"/api/v1/users/{op_id}", json={"assigned_farm_ids": [1, farm2_id]}, headers=admin)
    assert assign.status_code == 200
    mapping = client.get("/api/v1/users/farms", headers=admin).json()["data"]
    assert mapping[str(op_id)] == [1, farm2_id]

    assert sorted(f["id"] for f in client.get("/api/v1/farms", headers=op).json()["data"]) == [1, farm2_id]
    assert client.get(f"/api/v1/farms/{farm2_id}/zones", headers=op).status_code == 200
    assert client.get(f"/api/v1/zones/{zone2_id}/telemetry/latest", headers=op).status_code == 200
    assert client.post(f"/api/v1/devices/{pump2_id}/control", json={"action": "ON"}, headers=op).status_code == 200


# ==========================================
# 4. Task 1.4 Audit Log (FR-BE-06, FR-BE-07, NFR-02)
# ==========================================
AUDIT_LOG_KEYS = {
    "id",
    "timestamp",
    "user_id",
    "user_name",
    "role",
    "event_type",
    "farm_name",
    "zone_name",
    "device_name",
    "action",
    "details",
    "ip_address",
}


def _login_with_ip(email: str, password: str, ip: str) -> dict:
    res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={"X-Forwarded-For": ip},
    )
    assert res.status_code == 200, res.text
    return {
        "Authorization": f"Bearer {res.json()['data']['access_token']}",
        "X-Forwarded-For": ip,
    }


def test_FR_BE_07_audit_log_all_mutations_actor_context_and_diff():
    admin_ip = "203.0.113.10"
    op_ip = "203.0.113.20"
    logout_ip = "203.0.113.30"

    admin = _login_with_ip("admin@smartfarm.vn", "admin123", admin_ip)
    op = _login_with_ip("operator@smartfarm.vn", "operator123", op_ip)
    admin_logout = _login_with_ip("admin@smartfarm.vn", "admin123", logout_ip)

    with transaction() as conn:
        admin_row = conn.execute("SELECT id, full_name FROM users WHERE email = 'admin@smartfarm.vn'").fetchone()
        op_row = conn.execute("SELECT id, full_name FROM users WHERE email = 'operator@smartfarm.vn'").fetchone()
        farm1_name = conn.execute("SELECT name FROM farms WHERE id = 1").fetchone()["name"]
        zone1_name = conn.execute("SELECT name FROM zones WHERE id = 1").fetchone()["name"]
        pump1_name = conn.execute("SELECT name FROM devices WHERE id = 4").fetchone()["name"]
        soil1_name = conn.execute("SELECT name FROM devices WHERE hardware_uid = 'SOIL-Z1-01'").fetchone()["name"]

    # 1. logout
    assert client.post("/api/v1/auth/logout", headers=admin_logout).status_code == 200

    # 2. update_me (Operator updates name and password)
    new_op_name = "Trần Kỹ Thuật (Audit)"
    new_op_pw = "NewSecretPw#42"
    res = client.put(
        "/api/v1/auth/me",
        json={"full_name": new_op_name, "current_password": "operator123", "new_password": new_op_pw},
        headers=op,
    )
    assert res.status_code == 200

    # 3. control_device (Operator controls device 4)
    res = client.post(
        "/api/v1/devices/4/control",
        json={"action": "ON", "duration_minutes": 10},
        headers=op,
    )
    assert res.status_code == 200

    # 4. update_zone_thresholds (Admin)
    res = client.put(
        "/api/v1/zones/1/thresholds",
        json={
            "thresholds": [
                {
                    "metric": "SOIL",
                    "warning_min": 40.0,
                    "warning_max": 76.0,
                    "danger_min": 28.0,
                    "danger_max": 88.0,
                    "auto_actions": [{"trigger": "BELOW_DANGER_MIN", "action": "ON", "target_metric": "PUMP"}],
                }
            ]
        },
        headers=admin,
    )
    assert res.status_code == 200

    # 5. create_schedule & 6. delete_schedule (Admin)
    sched_id = client.post(
        "/api/v1/zones/1/schedules",
        json={"device_id": 4, "start_time": "05:30", "duration_minutes": 12, "days_of_week": [1, 3, 5]},
        headers=admin,
    ).json()["data"]["id"]
    assert client.delete(f"/api/v1/schedules/{sched_id}", headers=admin).status_code == 200

    # 7. acknowledge_alert (Operator)
    assert client.post("/api/v1/alerts/1/acknowledge", json={"note": "đã tưới bù"}, headers=op).status_code == 200

    # 8. create_user & 9. update_user (Admin)
    created_email = f"audit_u_{uuid.uuid4().hex[:6]}@smartfarm.vn"
    created_pw = "CreatedPw#99"
    new_uid = client.post(
        "/api/v1/users",
        json={
            "email": created_email,
            "full_name": "Nhân viên Audit",
            "password": created_pw,
            "role": "OPERATOR",
            "assigned_farm_ids": [1],
        },
        headers=admin,
    ).json()["data"]["id"]
    assert (
        client.put(
            f"/api/v1/users/{new_uid}",
            json={"full_name": "Nhân viên Audit 2", "role": "ADMIN", "assigned_farm_ids": [1]},
            headers=admin,
        ).status_code
        == 200
    )

    # 10. create_farm, 11. create_zone, 12. create_device (Admin)
    new_fid = client.post(
        "/api/v1/farms",
        json={"name": "Farm Audit", "location": "Lâm Đồng", "total_area": 1500.0},
        headers=admin,
    ).json()["data"]["id"]
    new_zid = client.post(
        f"/api/v1/farms/{new_fid}/zones",
        json={"name": "Zone Audit", "crop_type": "Cà chua", "area_m2": 300.0, "description": "Thử nghiệm"},
        headers=admin,
    ).json()["data"]["id"]
    new_did = client.post(
        "/api/v1/devices",
        json={
            "hardware_uid": f"AUDIT-DEV-{uuid.uuid4().hex[:6]}",
            "name": "Cảm biến Audit",
            "type": "SENSOR",
            "metrics": ["TEMP"],
            "zone_id": new_zid,
            "is_simulated": True,
        },
        headers=admin,
    ).json()["data"]["id"]

    with transaction() as conn:
        rows = conn.execute("SELECT * FROM audit_logs ORDER BY id").fetchall()

    # Verify no plaintext passwords or hashes leak into audit logs
    for r in rows:
        blob = f"{r['details'] or ''} {r['old_value'] or ''} {r['new_value'] or ''}"
        for secret in ("admin123", "operator123", new_op_pw, created_pw, "scrypt$"):
            assert secret not in blob, f"Secret leaked into audit log {r['id']}: {r['event_type']}"

    def _find(event_type: str, action_substr: str, role: str):
        matches = [
            r for r in rows
            if r["event_type"] == event_type and action_substr in r["action"] and r["role"] == role
        ]
        assert matches, f"Missing audit row for ({event_type}, {action_substr}, {role})"
        return matches[-1]

    # LOGIN
    r_login = _find("LOGIN", "Đăng nhập", "ADMIN")
    assert r_login["user_id"] == admin_row["id"]
    assert r_login["user_name"] == admin_row["full_name"]
    assert r_login["ip_address"] == logout_ip
    assert r_login["old_value"] is None
    assert r_login["new_value"]["email"] == "admin@smartfarm.vn"

    # LOGOUT
    r_logout = _find("LOGOUT", "Đăng xuất", "ADMIN")
    assert r_logout["user_id"] == admin_row["id"]
    assert r_logout["ip_address"] == logout_ip
    assert r_logout["old_value"]["revoked"] is False
    assert r_logout["new_value"]["revoked"] is True
    assert "->" in r_logout["details"]

    # PROFILE_UPDATE
    r_prof = _find("PROFILE_UPDATE", "Cập nhật hồ sơ", "OPERATOR")
    assert r_prof["user_id"] == op_row["id"]
    assert r_prof["user_name"] == new_op_name
    assert r_prof["ip_address"] == op_ip
    assert r_prof["old_value"] == {"full_name": op_row["full_name"], "password_changed": False}
    assert r_prof["new_value"] == {"full_name": new_op_name, "password_changed": True}
    assert "->" in r_prof["details"]

    # DEVICE_CONTROL
    r_ctrl = _find("DEVICE_CONTROL", f"Điều khiển {pump1_name}", "OPERATOR")
    assert r_ctrl["user_id"] == op_row["id"]
    assert r_ctrl["ip_address"] == op_ip
    assert r_ctrl["farm_id"] == 1 and r_ctrl["farm_name"] == farm1_name
    assert r_ctrl["zone_id"] == 1 and r_ctrl["zone_name"] == zone1_name
    assert r_ctrl["device_id"] == 4 and r_ctrl["device_name"] == pump1_name
    assert r_ctrl["old_value"] == {"state": "OFF", "mode": "AUTO"}
    assert r_ctrl["new_value"] == {"state": "ON", "mode": "MANUAL", "duration_minutes": 10}
    assert "->" in r_ctrl["details"]

    # UPDATE THRESHOLDS
    r_th = _find("CONFIG_CHANGE", "Cập nhật ngưỡng", "ADMIN")
    assert r_th["user_id"] == admin_row["id"]
    assert r_th["ip_address"] == admin_ip
    assert r_th["farm_id"] == 1 and r_th["farm_name"] == farm1_name
    assert r_th["zone_id"] == 1 and r_th["zone_name"] == zone1_name
    assert r_th["old_value"]["SOIL"]["warning_min"] == 45.0
    assert r_th["new_value"]["SOIL"]["warning_min"] == 40.0
    assert "->" in r_th["details"]

    # CREATE & DELETE SCHEDULE
    r_cs = _find("CONFIG_CHANGE", f"Tạo lịch trình #{sched_id}", "ADMIN")
    assert r_cs["farm_id"] == 1 and r_cs["zone_id"] == 1 and r_cs["device_id"] == 4
    assert r_cs["device_name"] == pump1_name
    assert r_cs["old_value"] is None and r_cs["new_value"]["id"] == sched_id
    assert "->" in r_cs["details"]

    r_ds = _find("CONFIG_CHANGE", f"Xóa lịch trình #{sched_id}", "ADMIN")
    assert r_ds["farm_id"] == 1 and r_ds["zone_id"] == 1 and r_ds["device_id"] == 4
    assert r_ds["old_value"]["id"] == sched_id and r_ds["new_value"] is None
    assert "->" in r_ds["details"]

    # ALERT_ACK
    r_ack = _find("ALERT_ACK", "Xác nhận xử lý sự cố #1", "OPERATOR")
    assert r_ack["user_id"] == op_row["id"]
    assert r_ack["ip_address"] == op_ip
    assert r_ack["farm_id"] == 1 and r_ack["farm_name"] == farm1_name
    assert r_ack["zone_id"] == 1 and r_ack["zone_name"] == zone1_name
    assert r_ack["device_name"] == soil1_name
    assert r_ack["old_value"]["status"] == "UNACKNOWLEDGED"
    assert r_ack["new_value"] == {"status": "ACKNOWLEDGED", "note": "đã tưới bù"}
    assert "->" in r_ack["details"]

    # CREATE & UPDATE USER
    r_cu = _find("USER_MANAGEMENT", f"Tạo tài khoản #{new_uid}", "ADMIN")
    assert r_cu["user_id"] == admin_row["id"] and r_cu["ip_address"] == admin_ip
    assert r_cu["old_value"] is None
    assert r_cu["new_value"]["email"] == created_email and r_cu["new_value"]["role"] == "OPERATOR"

    r_uu = _find("USER_MANAGEMENT", f"Cập nhật tài khoản #{new_uid}", "ADMIN")
    assert r_uu["old_value"]["role"] == "OPERATOR" and r_uu["new_value"]["role"] == "ADMIN"
    assert "->" in r_uu["details"]

    # CREATE FARM, ZONE, DEVICE
    r_farm = _find("CONFIG_CHANGE", "Tạo nông trại mới", "ADMIN")
    assert r_farm["farm_id"] == new_fid and r_farm["farm_name"] == "Farm Audit"
    assert r_farm["old_value"] is None and r_farm["new_value"]["id"] == new_fid

    r_zone = _find("CONFIG_CHANGE", "Tạo khu vực canh tác mới", "ADMIN")
    assert r_zone["farm_id"] == new_fid and r_zone["farm_name"] == "Farm Audit"
    assert r_zone["zone_id"] == new_zid and r_zone["zone_name"] == "Zone Audit"
    assert r_zone["old_value"] is None and r_zone["new_value"]["id"] == new_zid

    r_dev = _find("CONFIG_CHANGE", "Đăng ký thiết bị mới", "ADMIN")
    assert r_dev["farm_id"] == new_fid and r_dev["farm_name"] == "Farm Audit"
    assert r_dev["zone_id"] == new_zid and r_dev["zone_name"] == "Zone Audit"
    assert r_dev["device_id"] == new_did and r_dev["device_name"] == "Cảm biến Audit"
    assert r_dev["old_value"] is None and r_dev["new_value"]["id"] == new_did


def test_FR_BE_07_audit_log_system_actors_simulator_and_mqtt():
    with transaction() as conn:
        conn.execute("UPDATE actuator_states SET state = 'OFF', mode = 'AUTO' WHERE device_id = 4")
        conn.execute("UPDATE thresholds SET danger_min = 70.0, warning_min = 70.0 WHERE zone_id = 1 AND metric = 'SOIL'")

    asyncio.run(simulator._generate_step())

    with transaction() as conn:
        sim_log = conn.execute(
            """
            SELECT * FROM audit_logs
            WHERE user_name = 'Hệ thống tự động (Simulator)'
            ORDER BY id DESC LIMIT 1
            """
        ).fetchone()
    assert sim_log is not None
    assert sim_log["user_id"] is None
    assert sim_log["role"] == "SYSTEM"
    assert sim_log["event_type"] == "DEVICE_CONTROL"
    assert sim_log["farm_id"] == 1 and sim_log["farm_name"] is not None
    assert sim_log["zone_id"] == 1 and sim_log["zone_name"] is not None
    assert sim_log["device_id"] == 4 and sim_log["device_name"] is not None
    assert sim_log["old_value"] == {"state": "OFF", "mode": "AUTO"}
    assert sim_log["new_value"]["state"] == "ON"
    assert sim_log["new_value"]["mode"] == "AUTO"
    assert "->" in sim_log["details"]

    bridge = BackendMqttBridge()
    assert bridge.ingest_actuator_state("PUMP", "0", now=100.0) is True

    with transaction() as conn:
        mqtt_log = conn.execute(
            """
            SELECT * FROM audit_logs
            WHERE user_name = 'Thiết bị hiện trường (MQTT)'
            ORDER BY id DESC LIMIT 1
            """
        ).fetchone()
    assert mqtt_log is not None
    assert mqtt_log["user_id"] is None
    assert mqtt_log["role"] == "SYSTEM"
    assert mqtt_log["event_type"] == "DEVICE_CONTROL"
    assert mqtt_log["farm_id"] == 1 and mqtt_log["farm_name"] is not None
    assert mqtt_log["zone_id"] == 1 and mqtt_log["zone_name"] is not None
    assert mqtt_log["device_id"] == 4 and mqtt_log["device_name"] is not None
    assert mqtt_log["old_value"] == {"state": "ON", "mode": "AUTO"}
    assert mqtt_log["new_value"] == {"state": "OFF", "mode": "MANUAL"}
    assert "->" in mqtt_log["details"]


def test_FR_BE_06_audit_log_filters_and_pagination():
    admin = _login_with_ip("admin@smartfarm.vn", "admin123", "203.0.113.40")
    op = _login_with_ip("operator@smartfarm.vn", "operator123", "203.0.113.41")

    farm2_id = client.post(
        "/api/v1/farms",
        json={"name": "Farm Filter 2", "location": "Huế", "total_area": 500.0},
        headers=admin,
    ).json()["data"]["id"]
    zone2_id = client.post(
        f"/api/v1/farms/{farm2_id}/zones",
        json={"name": "Zone Filter 2", "crop_type": "Dưa", "area_m2": 100.0},
        headers=admin,
    ).json()["data"]["id"]
    pump2_id = client.post(
        "/api/v1/devices",
        json={"hardware_uid": "PUMP-FLT-02", "name": "Bơm F2 Filter", "type": "ACTUATOR", "metrics": ["PUMP"], "zone_id": zone2_id},
        headers=admin,
    ).json()["data"]["id"]

    assert client.post("/api/v1/devices/4/control", json={"action": "ON"}, headers=op).status_code == 200
    assert client.post(f"/api/v1/devices/{pump2_id}/control", json={"action": "ON"}, headers=admin).status_code == 200

    with transaction() as conn:
        op_id = conn.execute("SELECT id FROM users WHERE email = 'operator@smartfarm.vn'").fetchone()["id"]
        all_total = conn.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]

    # Exact 12 keys on response rows
    all_res = client.get("/api/v1/audit-logs?page=1&limit=5", headers=admin)
    assert all_res.status_code == 200
    body = all_res.json()
    assert body["pagination"]["total"] == all_total
    assert body["pagination"]["total_pages"] == (all_total + 4) // 5
    assert len(body["data"]) == 5
    for item in body["data"]:
        assert set(item.keys()) == AUDIT_LOG_KEYS

    # Filter by farm_id, zone_id, user_id, event_type
    f2_res = client.get(f"/api/v1/audit-logs?farm_id={farm2_id}", headers=admin).json()
    assert f2_res["pagination"]["total"] == 4
    assert len(f2_res["data"]) == 4
    assert all(r["farm_name"] == "Farm Filter 2" for r in f2_res["data"])

    z2_ctrl = client.get(
        f"/api/v1/audit-logs?farm_id={farm2_id}&zone_id={zone2_id}&event_type=DEVICE_CONTROL",
        headers=admin,
    ).json()
    assert z2_ctrl["pagination"]["total"] == 1
    assert z2_ctrl["data"][0]["device_name"] == "Bơm F2 Filter"

    op_ctrl = client.get(
        f"/api/v1/audit-logs?user_id={op_id}&event_type=DEVICE_CONTROL",
        headers=admin,
    ).json()
    assert op_ctrl["pagination"]["total"] == 1
    assert op_ctrl["data"][0]["role"] == "OPERATOR"

    # Filter by from/to (YYYY-MM-DD, ISO, future range, invalid)
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    tomorrow = (datetime.datetime.now(datetime.timezone.utc).date() + datetime.timedelta(days=1)).isoformat()
    day_res = client.get(f"/api/v1/audit-logs?from={today}&to={today}", headers=admin).json()
    assert day_res["pagination"]["total"] == all_total

    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    iso_res = client.get(f"/api/v1/audit-logs?to={now_iso}", headers=admin).json()
    assert iso_res["pagination"]["total"] == all_total

    empty_res = client.get(f"/api/v1/audit-logs?from={tomorrow}", headers=admin).json()
    assert empty_res["pagination"]["total"] == 0
    assert empty_res["pagination"]["total_pages"] == 0
    assert empty_res["data"] == []

    bad_res = client.get("/api/v1/audit-logs?from=not-a-date", headers=admin)
    assert bad_res.status_code == 400


def test_NFR_02_audit_log_immutable_api_and_db_trigger():
    admin = _login_with_ip("admin@smartfarm.vn", "admin123", "203.0.113.50")
    op = _login_with_ip("operator@smartfarm.vn", "operator123", "203.0.113.51")

    for url in ("/api/v1/audit-logs", "/api/v1/audit-logs/1"):
        for method in ("PUT", "PATCH", "DELETE"):
            assert client.request(method, url, headers=admin).status_code == 405
            assert client.request(method, url, headers=op).status_code == 403
            assert client.request(method, url).status_code == 401

    with transaction() as conn:
        before = conn.execute("SELECT id, action FROM audit_logs ORDER BY id").fetchall()
    assert before

    with pytest.raises(psycopg.errors.RaiseException, match="append-only"):
        with transaction() as conn:
            conn.execute("UPDATE audit_logs SET action = 'hacked'")

    with pytest.raises(psycopg.errors.RaiseException, match="append-only"):
        with transaction() as conn:
            conn.execute("DELETE FROM audit_logs")

    with pytest.raises(psycopg.errors.RaiseException, match="append-only"):
        with transaction() as conn:
            conn.execute("TRUNCATE audit_logs")

    with transaction() as conn:
        after = conn.execute("SELECT id, action FROM audit_logs ORDER BY id").fetchall()
    assert after == before


# ==========================================
# 5. Task 1.5 Admin CRUD (FR-BE-04, FR-BE-09, FR-BE-10, FR-BE-11)
# ==========================================
def test_FR_BE_09_user_status_lock_unlock_and_self_lock_guard():
    admin = _login_with_ip("admin@smartfarm.vn", "admin123", "203.0.113.60")
    op = _login_with_ip("operator@smartfarm.vn", "operator123", "203.0.113.61")

    with transaction() as conn:
        admin_id = conn.execute("SELECT id FROM users WHERE email = 'admin@smartfarm.vn'").fetchone()["id"]
        op_id = conn.execute("SELECT id FROM users WHERE email = 'operator@smartfarm.vn'").fetchone()["id"]

    # Operator không có quyền khóa/mở khóa (403)
    assert client.patch(f"/api/v1/users/{admin_id}/status", json={"is_active": False}, headers=op).status_code == 403
    # Tự khóa bản thân (409) & tự hạ quyền (409)
    assert client.patch(f"/api/v1/users/{admin_id}/status", json={"is_active": False}, headers=admin).status_code == 409
    assert client.put(f"/api/v1/users/{admin_id}", json={"role": "OPERATOR"}, headers=admin).status_code == 409
    # Không tồn tại (404)
    assert client.patch("/api/v1/users/99999/status", json={"is_active": False}, headers=admin).status_code == 404

    # Khóa Operator -> thu hồi session cũ (401), chặn đăng nhập mới (403), GET /users is_active=0
    lock_res = client.patch(f"/api/v1/users/{op_id}/status", json={"is_active": False}, headers=admin)
    assert lock_res.status_code == 200
    assert lock_res.json()["data"]["is_active"] == 0
    assert client.get("/api/v1/auth/me", headers=op).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "operator@smartfarm.vn", "password": "operator123"},
            headers={"X-Forwarded-For": "203.0.113.62"},
        ).status_code
        == 403
    )
    users_data = client.get("/api/v1/users", headers=admin).json()["data"]
    assert next(u for u in users_data if u["id"] == op_id)["is_active"] == 0

    # Mở khóa Operator -> đăng nhập lại thành công
    unlock_res = client.patch(f"/api/v1/users/{op_id}/status", json={"is_active": True}, headers=admin)
    assert unlock_res.status_code == 200
    assert unlock_res.json()["data"]["is_active"] == 1
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "operator@smartfarm.vn", "password": "operator123"},
            headers={"X-Forwarded-For": "203.0.113.63"},
        ).status_code
        == 200
    )

    with transaction() as conn:
        logs = conn.execute(
            "SELECT * FROM audit_logs WHERE event_type = 'USER_MANAGEMENT' AND action LIKE %s ORDER BY id",
            (f"%#{op_id}",),
        ).fetchall()
    assert len(logs) >= 2
    assert logs[-2]["old_value"]["is_active"] is True and logs[-2]["new_value"]["is_active"] is False
    assert "->" in logs[-2]["details"]
    assert logs[-1]["old_value"]["is_active"] is False and logs[-1]["new_value"]["is_active"] is True
    assert "->" in logs[-1]["details"]


def test_FR_BE_10_farm_update_delete_conflict_and_soft_delete():
    admin = _login_with_ip("admin@smartfarm.vn", "admin123", "203.0.113.70")
    op = _login_with_ip("operator@smartfarm.vn", "operator123", "203.0.113.71")

    farm_id = client.post(
        "/api/v1/farms",
        json={"name": "Farm CRUD", "location": "Lâm Đồng", "total_area": 1000.0},
        headers=admin,
    ).json()["data"]["id"]
    with transaction() as conn:
        op_id = conn.execute("SELECT id FROM users WHERE email = 'operator@smartfarm.vn'").fetchone()["id"]
        conn.execute("INSERT INTO user_farms (user_id, farm_id) VALUES (%s, %s)", (op_id, farm_id))
    zone_id = client.post(
        f"/api/v1/farms/{farm_id}/zones",
        json={"name": "Zone Temp", "crop_type": "Cải", "area_m2": 100.0},
        headers=admin,
    ).json()["data"]["id"]

    # RBAC (403) & 404
    assert client.put(f"/api/v1/farms/{farm_id}", json={"name": "Hack"}, headers=op).status_code == 403
    assert client.delete(f"/api/v1/farms/{farm_id}", headers=op).status_code == 403
    assert client.put("/api/v1/farms/99999", json={"name": "X"}, headers=admin).status_code == 404
    assert client.delete("/api/v1/farms/99999", headers=admin).status_code == 404

    # PUT farm happy path
    upd = client.put(
        f"/api/v1/farms/{farm_id}",
        json={"name": "Farm CRUD Updated", "location": "Đà Lạt", "total_area": 1500.0},
        headers=admin,
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["name"] == "Farm CRUD Updated"
    assert upd.json()["data"]["total_area"] == 1500.0

    # DELETE farm khi còn zone active -> 409
    assert client.delete(f"/api/v1/farms/{farm_id}", headers=admin).status_code == 409

    # Xóa zone trước -> DELETE farm soft-delete thành công
    assert client.delete(f"/api/v1/zones/{zone_id}", headers=admin).status_code == 200
    del_res = client.delete(f"/api/v1/farms/{farm_id}", headers=admin)
    assert del_res.status_code == 200

    # Ẩn khỏi GET /farms, lặp lại PUT/DELETE -> 404, DB giữ is_active=FALSE và dọn user_farms
    farms = client.get("/api/v1/farms", headers=admin).json()["data"]
    assert all(f["id"] != farm_id for f in farms)
    assert client.put(f"/api/v1/farms/{farm_id}", json={"name": "Ghost"}, headers=admin).status_code == 404
    assert client.delete(f"/api/v1/farms/{farm_id}", headers=admin).status_code == 404

    with transaction() as conn:
        db_farm = conn.execute("SELECT is_active FROM farms WHERE id = %s", (farm_id,)).fetchone()
        uf_cnt = conn.execute("SELECT COUNT(*) FROM user_farms WHERE farm_id = %s", (farm_id,)).fetchone()[0]
        upd_log = conn.execute(
            "SELECT * FROM audit_logs WHERE farm_id = %s AND action = %s ORDER BY id DESC LIMIT 1",
            (farm_id, f"Cập nhật nông trại #{farm_id}"),
        ).fetchone()
        del_log = conn.execute(
            "SELECT * FROM audit_logs WHERE farm_id = %s AND action = %s ORDER BY id DESC LIMIT 1",
            (farm_id, f"Xóa nông trại #{farm_id}"),
        ).fetchone()
    assert db_farm["is_active"] is False
    assert uf_cnt == 0
    assert upd_log["old_value"]["name"] == "Farm CRUD" and upd_log["new_value"]["name"] == "Farm CRUD Updated"
    assert "->" in upd_log["details"]
    assert del_log["old_value"]["is_active"] is True and del_log["new_value"]["is_active"] is False
    assert "->" in del_log["details"]


def test_FR_BE_10_zone_update_delete_conflict_and_soft_delete():
    admin = _login_with_ip("admin@smartfarm.vn", "admin123", "203.0.113.80")
    op = _login_with_ip("operator@smartfarm.vn", "operator123", "203.0.113.81")

    # Zone 1 đang có thiết bị/lịch trình -> 409
    assert client.delete("/api/v1/zones/1", headers=admin).status_code == 409

    zone_id = client.post(
        "/api/v1/farms/1/zones",
        json={"name": "Zone CRUD", "crop_type": "Xà lách", "area_m2": 200.0, "description": "Cũ"},
        headers=admin,
    ).json()["data"]["id"]
    dev_id = client.post(
        "/api/v1/devices",
        json={"hardware_uid": f"ZDEL-{uuid.uuid4().hex[:6]}", "name": "Cảm biến tạm", "type": "SENSOR", "metrics": ["TEMP"], "zone_id": zone_id},
        headers=admin,
    ).json()["data"]["id"]
    with transaction() as conn:
        conn.execute(
            "INSERT INTO telemetry (zone_id, device_id, metric, value) VALUES (%s, %s, 'TEMP', 25.5)",
            (zone_id, dev_id),
        )

    # RBAC (403) & 404
    assert client.put(f"/api/v1/zones/{zone_id}", json={"name": "Hack"}, headers=op).status_code == 403
    assert client.put("/api/v1/zones/99999", json={"name": "X"}, headers=admin).status_code == 404
    assert client.delete("/api/v1/zones/99999", headers=admin).status_code == 404

    # PUT zone happy path
    upd = client.put(
        f"/api/v1/zones/{zone_id}",
        json={"name": "Zone CRUD Mới", "crop_type": "Dâu", "area_m2": 250.0, "description": "Mới"},
        headers=admin,
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["name"] == "Zone CRUD Mới"

    # Còn device active -> 409
    assert client.delete(f"/api/v1/zones/{zone_id}", headers=admin).status_code == 409

    # Soft-delete device -> soft-delete zone thành công, giữ telemetry
    assert client.delete(f"/api/v1/devices/{dev_id}", headers=admin).status_code == 200
    assert client.delete(f"/api/v1/zones/{zone_id}", headers=admin).status_code == 200

    zones = client.get("/api/v1/farms/1/zones", headers=admin).json()["data"]
    assert all(z["id"] != zone_id for z in zones)
    assert client.put(f"/api/v1/zones/{zone_id}", json={"name": "Ghost"}, headers=admin).status_code == 404
    assert client.delete(f"/api/v1/zones/{zone_id}", headers=admin).status_code == 404

    with transaction() as conn:
        tel_cnt = conn.execute("SELECT COUNT(*) FROM telemetry WHERE zone_id = %s", (zone_id,)).fetchone()[0]
        upd_log = conn.execute(
            "SELECT * FROM audit_logs WHERE zone_id = %s AND action = %s ORDER BY id DESC LIMIT 1",
            (zone_id, f"Cập nhật phân khu #{zone_id}"),
        ).fetchone()
        del_log = conn.execute(
            "SELECT * FROM audit_logs WHERE zone_id = %s AND action = %s ORDER BY id DESC LIMIT 1",
            (zone_id, f"Xóa phân khu #{zone_id}"),
        ).fetchone()
    assert tel_cnt == 1
    assert upd_log["old_value"]["crop_type"] == "Xà lách" and upd_log["new_value"]["crop_type"] == "Dâu"
    assert "->" in upd_log["details"]
    assert del_log["old_value"]["is_active"] is True and del_log["new_value"]["is_active"] is False
    assert "->" in del_log["details"]


def test_FR_BE_11_device_update_move_zone_actuator_sync_and_delete():
    admin = _login_with_ip("admin@smartfarm.vn", "admin123", "203.0.113.90")
    op = _login_with_ip("operator@smartfarm.vn", "operator123", "203.0.113.91")

    zone2_id = client.post(
        "/api/v1/farms/1/zones",
        json={"name": "Zone Đích", "crop_type": "Hoa", "area_m2": 150.0},
        headers=admin,
    ).json()["data"]["id"]
    dev_id = client.post(
        "/api/v1/devices",
        json={"hardware_uid": f"CRUD-DEV-{uuid.uuid4().hex[:6]}", "name": "Sensor Gốc", "type": "SENSOR", "metrics": ["TEMP"], "zone_id": 1, "is_simulated": True},
        headers=admin,
    ).json()["data"]["id"]

    # RBAC (403) & 404
    assert client.put(f"/api/v1/devices/{dev_id}", json={"name": "Hack"}, headers=op).status_code == 403
    assert client.delete(f"/api/v1/devices/{dev_id}", headers=op).status_code == 403
    assert client.put("/api/v1/devices/99999", json={"name": "X"}, headers=admin).status_code == 404
    assert client.delete("/api/v1/devices/99999", headers=admin).status_code == 404
    assert client.put(f"/api/v1/devices/{dev_id}", json={"zone_id": 99999}, headers=admin).status_code == 404

    # Chuyển zone, đổi tên, metrics, is_simulated, SENSOR -> ACTUATOR (tự tạo actuator_states)
    upd = client.put(
        f"/api/v1/devices/{dev_id}",
        json={
            "name": "Bơm Đã Chuyển",
            "zone_id": zone2_id,
            "type": "ACTUATOR",
            "metrics": ["pump"],
            "is_simulated": False,
        },
        headers=admin,
    )
    assert upd.status_code == 200
    body = upd.json()["data"]
    assert body["zone_id"] == zone2_id
    assert body["type"] == "ACTUATOR"
    assert body["metrics"] == ["PUMP"]
    assert body["is_simulated"] == 0

    acts = client.get(f"/api/v1/zones/{zone2_id}/actuators", headers=admin).json()["data"]
    assert any(a["device_id"] == dev_id for a in acts)

    # Tạo lịch active -> chặn DELETE (409) và chặn đổi ngược ACTUATOR -> SENSOR (409)
    sched_id = client.post(
        f"/api/v1/zones/{zone2_id}/schedules",
        json={"device_id": dev_id, "start_time": "08:00", "duration_minutes": 10, "days_of_week": [1, 2], "is_active": True},
        headers=admin,
    ).json()["data"]["id"]
    assert client.delete(f"/api/v1/devices/{dev_id}", headers=admin).status_code == 409
    assert client.put(f"/api/v1/devices/{dev_id}", json={"type": "SENSOR"}, headers=admin).status_code == 409

    # Xóa lịch + tạo telemetry & alert -> DELETE device soft-delete, giữ lịch sử
    assert client.delete(f"/api/v1/schedules/{sched_id}", headers=admin).status_code == 200
    with transaction() as conn:
        conn.execute(
            "INSERT INTO telemetry (zone_id, device_id, metric, value) VALUES (%s, %s, 'PUMP', 1.0)",
            (zone2_id, dev_id),
        )
        alert_id = conn.execute(
            "INSERT INTO alerts (zone_id, device_id, metric, severity, message) VALUES (%s, %s, 'PUMP', 'INFO', 'Giữ lịch sử') RETURNING id",
            (zone2_id, dev_id),
        ).fetchone()["id"]

    assert client.delete(f"/api/v1/devices/{dev_id}", headers=admin).status_code == 200
    assert all(d["id"] != dev_id for d in client.get("/api/v1/devices", headers=admin).json()["data"])
    assert all(a["device_id"] != dev_id for a in client.get(f"/api/v1/zones/{zone2_id}/actuators", headers=admin).json()["data"])
    assert client.post(f"/api/v1/devices/{dev_id}/control", json={"action": "ON"}, headers=admin).status_code == 404
    assert client.delete(f"/api/v1/devices/{dev_id}", headers=admin).status_code == 404

    with transaction() as conn:
        tel_cnt = conn.execute("SELECT COUNT(*) FROM telemetry WHERE device_id = %s", (dev_id,)).fetchone()[0]
        al_cnt = conn.execute("SELECT COUNT(*) FROM alerts WHERE id = %s", (alert_id,)).fetchone()[0]
        upd_log = conn.execute(
            "SELECT * FROM audit_logs WHERE device_id = %s AND action = %s ORDER BY id DESC LIMIT 1",
            (dev_id, f"Cập nhật thiết bị #{dev_id}"),
        ).fetchone()
        del_log = conn.execute(
            "SELECT * FROM audit_logs WHERE device_id = %s AND action = %s ORDER BY id DESC LIMIT 1",
            (dev_id, f"Xóa thiết bị #{dev_id}"),
        ).fetchone()
    assert tel_cnt == 1 and al_cnt == 1
    assert upd_log["zone_id"] == zone2_id and upd_log["old_value"]["zone_id"] == 1
    assert "->" in upd_log["details"]
    assert del_log["old_value"]["is_active"] is True and del_log["new_value"]["is_active"] is False
    assert "->" in del_log["details"]


def test_FR_BE_04_schedule_update_and_delete_404():
    admin = _login_with_ip("admin@smartfarm.vn", "admin123", "203.0.113.100")
    op = _login_with_ip("operator@smartfarm.vn", "operator123", "203.0.113.101")

    sched_id = client.post(
        "/api/v1/zones/1/schedules",
        json={"device_id": 4, "start_time": "06:30", "duration_minutes": 10, "days_of_week": [1, 3, 5], "is_active": True},
        headers=admin,
    ).json()["data"]["id"]

    # RBAC (403), 404, 400 validation
    assert client.put(f"/api/v1/schedules/{sched_id}", json={"duration_minutes": 20}, headers=op).status_code == 403
    assert client.delete(f"/api/v1/schedules/{sched_id}", headers=op).status_code == 403
    assert client.put("/api/v1/schedules/99999", json={"duration_minutes": 20}, headers=admin).status_code == 404
    assert client.delete("/api/v1/schedules/99999", headers=admin).status_code == 404
    assert client.put(f"/api/v1/schedules/{sched_id}", json={"duration_minutes": 0}, headers=admin).status_code == 400
    assert client.put(f"/api/v1/schedules/{sched_id}", json={"days_of_week": [0, 8]}, headers=admin).status_code == 400

    # PUT schedule happy path
    upd = client.put(
        f"/api/v1/schedules/{sched_id}",
        json={"start_time": "18:45", "duration_minutes": 25, "days_of_week": [2, 4, 6], "is_active": False},
        headers=admin,
    )
    assert upd.status_code == 200
    assert upd.json()["data"]["start_time"] == "18:45"
    assert upd.json()["data"]["is_active"] is False

    listed = client.get("/api/v1/zones/1/schedules", headers=admin).json()["data"]
    matched = next(s for s in listed if s["id"] == sched_id)
    assert matched["start_time"] == "18:45"
    assert matched["duration_minutes"] == 25
    assert matched["days_of_week"] == [2, 4, 6]
    assert matched["is_active"] is False

    # DELETE lần 1 -> 200, lần 2 -> 404
    assert client.delete(f"/api/v1/schedules/{sched_id}", headers=admin).status_code == 200
    assert client.delete(f"/api/v1/schedules/{sched_id}", headers=admin).status_code == 404

    with transaction() as conn:
        upd_log = conn.execute(
            "SELECT * FROM audit_logs WHERE action = %s ORDER BY id DESC LIMIT 1",
            (f"Cập nhật lịch trình #{sched_id}",),
        ).fetchone()
    assert upd_log["farm_id"] == 1 and upd_log["zone_id"] == 1 and upd_log["device_id"] == 4
    assert upd_log["old_value"]["start_time"] == "06:30" and upd_log["new_value"]["start_time"] == "18:45"
    assert "->" in upd_log["details"]
