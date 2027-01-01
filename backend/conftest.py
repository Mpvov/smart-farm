import pytest

from backend.testing import temporary_database


@pytest.fixture(autouse=True)
def isolated_db():
    with temporary_database():
        yield
