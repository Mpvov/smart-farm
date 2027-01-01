import pytest

from backend.testing import temporary_database


@pytest.fixture(autouse=True)
def isolated_db():
    from backend.main import _rate_buckets

    _rate_buckets.clear()
    with temporary_database():
        yield
    _rate_buckets.clear()
