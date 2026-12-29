from fastapi.testclient import TestClient

from atlas.api import app, token
from atlas.contract import generate

client = TestClient(app)


def headers(tenant="north", role="operator"):
    return {"Authorization": "Bearer " + token(tenant, role)}


def post(items):
    return client.post("/v1/batches", headers=headers(), json=items).json()


def test_ingest():
    assert client.post("/v1/batches", json=[]).status_code == 401
    assert post(generate()[:1] * 2 + [{}, generate()[-1]]) == [
        "accepted",
        "duplicate",
        "invalid",
        "denied",
    ]
