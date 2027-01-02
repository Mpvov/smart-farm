"""Tiện ích cho test: mỗi lần dùng tạo một schema PostgreSQL tạm rồi xóa, không đụng tới dữ liệu sẵn có."""
import atexit
import os
import uuid
from contextlib import contextmanager
from typing import Optional

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from backend.database import close_pool, database_url, init_db

_admin_conn: Optional[psycopg.Connection] = None
_admin_url: Optional[str] = None


def _close_admin() -> None:
    global _admin_conn, _admin_url
    if _admin_conn is not None and not _admin_conn.closed:
        _admin_conn.close()
    _admin_conn = None
    _admin_url = None


atexit.register(_close_admin)


def _get_admin(base_url: str) -> psycopg.Connection:
    global _admin_conn, _admin_url
    if _admin_conn is None or _admin_conn.closed or _admin_url != base_url:
        _close_admin()
        try:
            _admin_conn = psycopg.connect(base_url, autocommit=True, connect_timeout=10)
        except psycopg.OperationalError as exc:
            pytest.exit(f"Khong ket noi duoc PostgreSQL -> chay: docker compose up -d --wait\n{exc}", returncode=1)
        _admin_url = base_url
    return _admin_conn


@contextmanager
def temporary_database():
    base_url = database_url()
    admin = _get_admin(base_url)
    schema = f"test_{uuid.uuid4().hex}"
    previous = os.environ.get("DATABASE_URL")
    admin.execute(f"CREATE SCHEMA {schema}")
    os.environ["DATABASE_URL"] = make_conninfo(base_url, options=f"-csearch_path={schema}")
    try:
        init_db()
        yield
    finally:
        close_pool()
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous
        admin.execute(f"DROP SCHEMA {schema} CASCADE")
