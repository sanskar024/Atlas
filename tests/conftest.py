import uuid

import pytest

from atlas.db import connect, migrate, schema


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setenv("ATLAS_SCHEMA", "atlas_" + uuid.uuid4().hex)
    migrate()
    yield
    with connect() as c:
        c.execute(f"drop schema {schema()} cascade")
