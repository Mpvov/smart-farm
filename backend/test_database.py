import datetime
import os
import time

import psycopg
import pytest
from starlette.testclient import TestClient

from backend.database import _load_repo_env, close_pool, init_db, transaction
from backend.main import app

client = TestClient(app)


def _count(table):
    with transaction() as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def _admin_headers():
    res = client.post("/api/v1/auth/login", json={"email": "admin@smartfarm.vn", "password": "admin123"})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['data']['access_token']}"}


def test_NFR_02_data_survives_restart():
    headers = _admin_headers()
    created = client.post(
        "/api/v1/farms",
        json={"name": "Farm giữ lại", "location": "Đà Lạt", "total_area": 100.0},
        headers=headers,
    )
    assert created.status_code == 200
    before = {t: _count(t) for t in ("users", "farms", "devices", "telemetry", "audit_logs")}

    close_pool()  # như khi container khởi động lại
    init_db()

    assert {t: _count(t) for t in before} == before
    assert "Farm giữ lại" in [f["name"] for f in client.get("/api/v1/farms", headers=headers).json()["data"]]


@pytest.mark.parametrize("sql", ["UPDATE audit_logs SET action = 'x'", "DELETE FROM audit_logs", "TRUNCATE audit_logs"])
def test_NFR_02_audit_log_is_append_only(sql):
    before = _count("audit_logs")
    with pytest.raises(psycopg.errors.RaiseException):
        with transaction() as conn:
            conn.execute(sql)
    assert _count("audit_logs") == before


@pytest.mark.parametrize(
    "method,url,body",
    [
        ("POST", "/api/v1/farms/999/zones", {"name": "Z", "crop_type": "T", "area_m2": 10.0}),
        ("POST", "/api/v1/devices", {"hardware_uid": "U", "name": "D", "type": "SENSOR", "metrics": ["TEMP"], "zone_id": 999}),
        ("POST", "/api/v1/zones/1/schedules", {"device_id": 4, "start_time": "25:99", "duration_minutes": 5, "days_of_week": [1]}),
        ("POST", "/api/v1/zones/2/schedules", {"device_id": 4, "start_time": "07:00", "duration_minutes": 5, "days_of_week": [1]}),
        ("PUT", "/api/v1/zones/1/thresholds", {"thresholds": [{"metric": "SOIL", "warning_min": 80, "warning_max": 20, "danger_min": 0, "danger_max": 100}]}),
    ],
)
def test_invalid_data_returns_400_and_does_not_exhaust_pool(method, url, body):
    headers = {**_admin_headers(), "X-Forwarded-For": "198.51.100.8"}
    # Lặp nhiều hơn số kết nối tối đa của pool: nếu lỗi làm rò kết nối thì các lần sau sẽ bị treo
    for _ in range(12):
        assert client.request(method, url, json=body, headers=headers).status_code == 400
    assert client.get("/api/v1/farms", headers=headers).status_code == 200


def test_NFR_05_report_over_10000_records_under_2_seconds():
    headers = _admin_headers()
    start = datetime.datetime.now(datetime.timezone.utc)
    with transaction() as conn:
        conn.execute(
            """
            INSERT INTO telemetry (zone_id, device_id, metric, value, recorded_at)
            SELECT 1, 1, 'TEMP', 20 + g %% 10, %s::timestamptz - g * INTERVAL '1 minute' FROM generate_series(1, 10000) g
            """,
            (start,),
        )
    t0 = time.perf_counter()
    res = client.get("/api/v1/reports/analytics?zone_id=1", headers=headers)
    assert res.status_code == 200
    assert len(res.json()["data"]["series"]) == 24
    assert time.perf_counter() - t0 < 2.0


def test_worktree_loads_env_from_main_repo_fallback(tmp_path, monkeypatch):
    main_repo = tmp_path / "main"
    wt = tmp_path / "wt"
    (main_repo / ".git" / "worktrees" / "wt1").mkdir(parents=True)
    wt.mkdir()
    (main_repo / ".env").write_text("TEST_WORKTREE_VAR=from_main\n", encoding="utf-8")
    (wt / ".git").write_text(f"gitdir: {main_repo / '.git' / 'worktrees' / 'wt1'}\n", encoding="utf-8")

    monkeypatch.delenv("TEST_WORKTREE_VAR", raising=False)
    _load_repo_env(wt)
    assert os.environ.get("TEST_WORKTREE_VAR") == "from_main"

    monkeypatch.delenv("TEST_WORKTREE_VAR", raising=False)
    (wt / ".env").write_text("TEST_WORKTREE_VAR=from_wt\n", encoding="utf-8")
    _load_repo_env(wt)
    assert os.environ.get("TEST_WORKTREE_VAR") == "from_wt"
