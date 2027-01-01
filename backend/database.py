import datetime
import hashlib
import hmac
import os
import threading
from pathlib import Path
from typing import Any, Optional

import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool, PoolTimeout

def _load_repo_env(repo_root: Optional[Path] = None) -> None:
    root = repo_root or Path(__file__).resolve().parent.parent
    load_dotenv(root / ".env")
    dot_git = root / ".git"
    if not dot_git.is_file():
        return
    first = dot_git.read_text(encoding="utf-8", errors="ignore").strip()
    if not first.startswith("gitdir:"):
        return
    gitdir = Path(first.split(":", 1)[1].strip())
    if not gitdir.is_absolute():
        gitdir = (root / gitdir).resolve()
    if gitdir.parent.name == "worktrees" and gitdir.parent.parent.name == ".git":
        load_dotenv(gitdir.parent.parent.parent / ".env")


_load_repo_env()

# Khớp với docker-compose.yml, chỉ dùng cho máy lập trình.
LOCAL_DATABASE_URL = "postgresql://smartfarm:smartfarm@127.0.0.1:5432/smartfarm"
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")
INIT_LOCK_ID = 20261229

_pool: Optional[ConnectionPool] = None
_pool_url: Optional[str] = None
_pool_lock = threading.Lock()


class Row(dict):
    """Dòng kết quả đọc được theo tên cột (row["id"]) và theo vị trí (row[0])."""

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


def _row_factory(cursor):
    names = [c.name for c in cursor.description or []]
    return lambda values: Row(zip(names, values))


def _configure(conn: psycopg.Connection) -> None:
    # Mốc thời gian trả về API luôn là UTC, không phụ thuộc múi giờ của máy chủ CSDL.
    conn.execute("SET TIME ZONE 'UTC'")
    conn.commit()


SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${dk.hex()}"


def needs_rehash(stored_hash: str) -> bool:
    return not stored_hash.startswith("scrypt$")


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash:
        return False
    if stored_hash.startswith("scrypt$"):
        parts = stored_hash.split("$")
        if len(parts) != 6:
            return False
        try:
            n, r, p = int(parts[1]), int(parts[2]), int(parts[3])
            salt = bytes.fromhex(parts[4])
            expected = bytes.fromhex(parts[5])
            derived = hashlib.scrypt(
                password.encode("utf-8"),
                salt=salt,
                n=n,
                r=r,
                p=p,
                dklen=len(expected),
            )
        except (ValueError, MemoryError):
            return False
        return hmac.compare_digest(derived, expected)
    # Tương thích ngược cho hash SHA256 cũ trước phiếu 1.3
    legacy = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(legacy, stored_hash)


def database_url() -> str:
    return os.environ.get("DATABASE_URL") or LOCAL_DATABASE_URL


def close_pool() -> None:
    global _pool, _pool_url
    with _pool_lock:
        if _pool is not None:
            _pool.close()
        _pool = None
        _pool_url = None


def _get_pool() -> ConnectionPool:
    global _pool, _pool_url
    url = database_url()
    with _pool_lock:
        if _pool is None or _pool_url != url:
            if _pool is not None:
                _pool.close()
            _pool = ConnectionPool(
                url,
                min_size=1,
                max_size=8,
                timeout=10,
                kwargs={"row_factory": _row_factory},
                configure=_configure,
                check=ConnectionPool.check_connection,
                close_returns=True,
                open=True,
            )
            _pool_url = url
        return _pool


def transaction():
    """`with transaction() as conn:` tự commit, rollback khi có lỗi và luôn trả kết nối về pool."""
    return _get_pool().connection()


def get_db() -> psycopg.Connection:
    """Lấy kết nối thủ công: người gọi tự commit() và bắt buộc close(). Code mới nên dùng transaction()."""
    return _get_pool().getconn()


def init_db():
    """Tạo bảng còn thiếu và nạp dữ liệu mẫu khi CSDL trống. Chạy lại không mất dữ liệu."""
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        schema_sql = f.read()
    try:
        with transaction() as conn:
            # Hai tiến trình cùng khởi động thì tiến trình sau phải chờ, tránh nạp dữ liệu mẫu hai lần.
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (INIT_LOCK_ID,))
            conn.execute(schema_sql)
            if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
                seed_data(conn)
            # Đảm bảo DB đã seed sẵn vẫn gán Farm đầu tiên cho operator@smartfarm.vn
            conn.execute(
                """
                INSERT INTO user_farms (user_id, farm_id)
                SELECT u.id, f.id
                FROM users u
                CROSS JOIN LATERAL (SELECT id FROM farms ORDER BY id LIMIT 1) f
                WHERE lower(u.email) = 'operator@smartfarm.vn'
                  AND NOT EXISTS (SELECT 1 FROM user_farms uf WHERE uf.user_id = u.id)
                ON CONFLICT (user_id, farm_id) DO NOTHING
                """
            )
    except (psycopg.OperationalError, PoolTimeout) as exc:
        raise RuntimeError(
            "Không kết nối được PostgreSQL. Trên máy cá nhân: chạy `docker compose up -d --wait`. "
            "Trên server: kiểm tra biến môi trường DATABASE_URL."
        ) from exc


def seed_data(conn: psycopg.Connection):
    now = datetime.datetime.now(datetime.timezone.utc)
    farm_name = "Trang trại Đà Lạt Mộng Mơ"
    zones_spec = [
        ("Khu A - Dâu tây", "Dâu tây New Zealand", 1200.0, "Canh tác ngoài trời luống cao"),
        ("Khu B - Cà chua bi", "Cà chua bi Cherry", 1500.0, "Canh tác ngoài trời giàn leo"),
        ("Khu C - Xà lách thủy canh", "Xà lách Romaine", 1000.0, "Canh tác máng bán tự nhiên"),
        ("Khu D - Ớt chuông", "Ớt chuông Đà Lạt", 1300.0, "Canh tác ngoài trời luống thấp"),
    ]

    with conn.pipeline() as p:
        # 1-2. Users & Farm (gom 1 roundtrip)
        user_cursors = [
            conn.execute(
                "INSERT INTO users (email, password_hash, full_name, role, created_at) VALUES (%s, %s, %s, %s, %s) RETURNING id",
                (normalize_email(email), hash_password(password), full_name, role, now),
            )
            for email, password, full_name, role in [
                ("admin@smartfarm.vn", "admin123", "Quản Trị Viên (Owner)", "ADMIN"),
                ("operator@smartfarm.vn", "operator123", "Trần Kỹ Thuật (Operator)", "OPERATOR"),
            ]
        ]
        farm_cur = conn.execute(
            "INSERT INTO farms (name, location, total_area, created_at) VALUES (%s, %s, %s, %s) RETURNING id",
            (farm_name, "Phường 7, TP. Đà Lạt, Lâm Đồng", 5000.0, now),
        )
        p.sync()
        admin_id = user_cursors[0].fetchone()["id"]
        operator_id = user_cursors[1].fetchone()["id"]
        farm_id = farm_cur.fetchone()["id"]

        # 3. Zones & Operator farm assignment (gom 1 roundtrip)
        conn.execute(
            "INSERT INTO user_farms (user_id, farm_id, assigned_at) VALUES (%s, %s, %s) ON CONFLICT (user_id, farm_id) DO NOTHING",
            (operator_id, farm_id, now),
        )
        zone_cursors = [
            conn.execute(
                "INSERT INTO zones (farm_id, name, crop_type, area_m2, description, created_at) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                (farm_id, name, crop, area, desc, now),
            )
            for name, crop, area, desc in zones_spec
        ]
        p.sync()
        zone_ids = [c.fetchone()["id"] for c in zone_cursors]
        zone1 = zone_ids[0]

        # 4. Devices: Zone 1 gắn phần cứng thật (PoC), các Zone còn lại giả lập (gom 1 roundtrip)
        devices = [
            ("DHT20-Z1-01", "Cảm biến Vi khí hậu Z1", "SENSOR", ["TEMP", "HUMI"], zone1, False),
            ("SOIL-Z1-01", "Cảm biến Độ ẩm đất Z1", "SENSOR", ["SOIL"], zone1, False),
            ("LIGHT-Z1-01", "Cảm biến Ánh sáng Z1", "SENSOR", ["LIGHT"], zone1, False),
            ("PUMP-Z1-01", "Máy bơm tưới đất Z1", "ACTUATOR", ["PUMP"], zone1, False),
            ("VALVE-Z1-01", "Van điện từ luống Z1", "ACTUATOR", ["VALVE"], zone1, True),
            ("LED-Z1-01", "Đèn chiếu sáng xua côn trùng Z1", "ACTUATOR", ["LED"], zone1, False),
        ]
        for i, zid in enumerate(zone_ids[1:], start=2):
            devices += [
                (f"DHT20-Z{i}-01", f"Cảm biến Vi khí hậu Z{i}", "SENSOR", ["TEMP", "HUMI"], zid, True),
                (f"SOIL-Z{i}-01", f"Cảm biến Độ ẩm đất Z{i}", "SENSOR", ["SOIL"], zid, True),
                (f"LIGHT-Z{i}-01", f"Cảm biến Ánh sáng Z{i}", "SENSOR", ["LIGHT"], zid, True),
                (f"PUMP-Z{i}-01", f"Máy bơm tưới đất Z{i}", "ACTUATOR", ["PUMP"], zid, True),
                (f"LED-Z{i}-01", f"Đèn chiếu sáng Z{i}", "ACTUATOR", ["LED"], zid, True),
            ]
        device_cursors = [
            (
                uid,
                conn.execute(
                    "INSERT INTO devices (hardware_uid, name, type, metrics, zone_id, is_simulated, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
                    (uid, name, dtype, Jsonb(metrics), zid, is_sim, now),
                ),
            )
            for uid, name, dtype, metrics, zid, is_sim in devices
        ]
        p.sync()
        device_ids = {uid: cur.fetchone()["id"] for uid, cur in device_cursors}

        # 5-9. Actuator states, thresholds, schedules, telemetry, alert, audit logs (gom 1 roundtrip khi thoát pipeline)
        for uid, _, dtype, _, _, _ in devices:
            if dtype == "ACTUATOR":
                conn.execute(
                    "INSERT INTO actuator_states (device_id, last_action_at) VALUES (%s, %s)",
                    (device_ids[uid], now),
                )

        for metric, wmin, wmax, dmin, dmax, auto_actions in [
            ("TEMP", 18.0, 32.0, 15.0, 38.0, [{"trigger": "ABOVE_DANGER_MAX", "action": "ALERT"}]),
            ("HUMI", 50.0, 85.0, 40.0, 95.0, []),
            ("SOIL", 45.0, 75.0, 30.0, 85.0, [{"trigger": "BELOW_DANGER_MIN", "action": "ON", "target_metric": "PUMP"}]),
            ("LIGHT", 25.0, 100.0, 10.0, 100.0, []),
        ]:
            conn.execute(
                """
                INSERT INTO thresholds (zone_id, metric, warning_min, warning_max, danger_min, danger_max, auto_actions)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (zone1, metric, wmin, wmax, dmin, dmax, Jsonb(auto_actions)),
            )

        for start_time, minutes in [("06:00", 15), ("17:00", 20)]:
            conn.execute(
                "INSERT INTO schedules (device_id, start_time, duration_minutes, days_of_week) VALUES (%s, %s, %s, %s)",
                (device_ids["PUMP-Z1-01"], start_time, minutes, Jsonb([1, 2, 3, 4, 5, 6, 7])),
            )

        base_time = now - datetime.timedelta(hours=24)
        rows = []
        for hour in range(25):
            t = base_time + datetime.timedelta(hours=hour)
            for uid, metric, value in [
                ("DHT20-Z1-01", "TEMP", 22.0 + 5.0 * (hour % 12) / 12.0),
                ("DHT20-Z1-01", "HUMI", 75.0 - 10.0 * (hour % 12) / 12.0),
                ("SOIL-Z1-01", "SOIL", 58.0 + 4.0 * (hour % 6) / 6.0),
                ("LIGHT-Z1-01", "LIGHT", 75.0 if 6 <= (hour % 24) <= 18 else 15.0),
            ]:
                rows.append((zone1, device_ids[uid], metric, round(value, 1), t))
        with conn.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO telemetry (zone_id, device_id, metric, value, recorded_at) VALUES (%s, %s, %s, %s, %s)",
                rows,
            )

        conn.execute(
            "INSERT INTO alerts (zone_id, device_id, metric, severity, message, created_at) VALUES (%s, %s, 'SOIL', 'WARNING', %s, %s)",
            (zone1, device_ids["SOIL-Z1-01"], "Độ ẩm đất Khu A đang giảm dần về mức cảnh báo (42.5%)", now),
        )

        for event_type, device_uid, device_name, action, details in [
            ("DEVICE_CONTROL", "PUMP-Z1-01", "Máy bơm tưới đất Z1", "Bật máy bơm thủ công", "Chạy tưới bù ẩm 15 phút"),
            ("CONFIG_CHANGE", None, None, "Cập nhật ngưỡng an toàn", "Đặt ngưỡng độ ẩm đất an toàn 45% - 75%"),
        ]:
            conn.execute(
                """
                INSERT INTO audit_logs (timestamp, user_id, user_name, role, event_type, farm_id, zone_id, device_id,
                                        farm_name, zone_name, device_name, action, details, ip_address)
                VALUES (%s, %s, 'Quản Trị Viên (Admin)', 'ADMIN', %s, %s, %s, %s, %s, 'Khu A - Dâu tây', %s, %s, %s, '127.0.0.1')
                """,
                (now, admin_id, event_type, farm_id, zone1, device_ids.get(device_uid), farm_name, device_name, action, details),
            )


def log_audit(
    user_id: Optional[int],
    user_name: str,
    role: str,
    event_type: str,
    action: str,
    details: Optional[str] = None,
    farm_name: Optional[str] = None,
    zone_name: Optional[str] = None,
    device_name: Optional[str] = None,
    ip_address: Optional[str] = "127.0.0.1",
    farm_id: Optional[int] = None,
    zone_id: Optional[int] = None,
    device_id: Optional[int] = None,
    old_value: Optional[Any] = None,
    new_value: Optional[Any] = None,
    conn: Optional[psycopg.Connection] = None,
):
    sql = """
        INSERT INTO audit_logs (
            user_id, user_name, role, event_type,
            farm_id, zone_id, device_id,
            farm_name, zone_name, device_name,
            action, details, old_value, new_value, ip_address
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    params = (
        user_id,
        user_name,
        role,
        event_type,
        farm_id,
        zone_id,
        device_id,
        farm_name,
        zone_name,
        device_name,
        action,
        details,
        Jsonb(old_value) if old_value is not None else None,
        Jsonb(new_value) if new_value is not None else None,
        ip_address,
    )
    if conn is not None:
        conn.execute(sql, params)
    else:
        with transaction() as tx_conn:
            tx_conn.execute(sql, params)
