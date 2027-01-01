import asyncio
import hashlib
import uuid
import pytest
from starlette.testclient import TestClient
from backend.main import app
from backend.database import get_db, hash_password, init_db, transaction, verify_password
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


@pytest.mark.xfail(strict=True, reason="CHUA LAM FR-BE-10: chua co route DELETE zone")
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
