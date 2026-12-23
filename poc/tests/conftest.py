"""Set SANAD_TEST_POSTGRES to a server URL to run the storage tests on PostgreSQL too."""
import os
from uuid import uuid4

import psycopg
import pytest

SERVER = os.getenv("SANAD_TEST_POSTGRES", "")


@pytest.fixture(params=["sqlite", "postgres"])
def database_url(request, tmp_path):
    if request.param == "sqlite":
        yield str(tmp_path / "test.db")
        return
    if not SERVER:
        pytest.skip("no PostgreSQL server")
    name = f"test_{uuid4().hex[:8]}"
    with psycopg.connect(f"{SERVER}/postgres", autocommit=True) as server:
        server.execute(f"CREATE DATABASE {name}")
        yield f"{SERVER}/{name}"
        server.execute(f"DROP DATABASE {name} WITH (FORCE)")
