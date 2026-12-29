from test_2 import client, headers, post
from test_5 import change, findings

from atlas.contract import generate


def test_access():
    post([change(generate()[0], 2, False)])
    path = "/v1/findings/" + findings()[0]["fingerprint"] + "/ack"
    assert client.post(path, headers=headers(role="viewer")).status_code == 403
    assert client.post(path, headers=headers("south")).status_code == 404
    assert client.post(path, headers=headers()).status_code == 200
    assert findings()[0]["acknowledged"]
    assert client.get("/v1/session", headers=headers("south", "viewer")).json() == {
        "tenant": "south",
        "role": "viewer",
    }


def test_observability():
    from atlas.telemetry import exporter, reader

    post([generate()[0], {}])
    assert client.get("/v1/projections", headers=headers()).json()["kafka"]["stale"]
    assert {"policy", "ingest"} <= {span.name for span in exporter.get_finished_spans()}
    names = {
        m.name
        for res in reader.get_metrics_data().resource_metrics
        for scope in res.scope_metrics
        for m in scope.metrics
    }
    assert {
        "policy.latency",
        "ingest.lag",
        "quarantine.rate",
        "projection.pending",
    } <= names
