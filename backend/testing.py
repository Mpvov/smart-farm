"""Tiện ích cho test: mỗi lần dùng tạo một schema PostgreSQL tạm rồi xóa, không đụng tới dữ liệu sẵn có."""
import os
import uuid
from contextlib import contextmanager

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from backend.database import close_pool, database_url, init_db


@contextmanager
def temporary_database():
    base_url = database_url()
    try:
        admin = psycopg.connect(base_url, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as exc:
        pytest.exit(f"Khong ket noi duoc PostgreSQL -> chay: docker compose up -d --wait\n{exc}", returncode=1)

    schema = f"test_{uuid.uuid4().hex}"
    previous = os.environ.get("DATABASE_URL")
    with admin:
        admin.execute(f"CREATE SCHEMA {schema}")
        os.environ["DATABASE_URL"] = make_conninfo(base_url, options=f"-csearch_path={schema}")
        try:
            init_db()
            yield
        finally:
            close_pool()
            if previous is None:
                del os.environ["DATABASE_URL"]
            else:
                os.environ["DATABASE_URL"] = previous
            admin.execute(f"DROP SCHEMA {schema} CASCADE")
