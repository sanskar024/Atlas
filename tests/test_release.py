from datetime import datetime, timezone

from test_2 import post

from atlas.api import ingest
from atlas.contract import generate
from atlas.db import db
from atlas.graph import graph


def test_duplicate_alias():
    a = generate()[0]
    alias = dict(a, event="alias")
    assert post([a, alias, alias]) == ["accepted", "duplicate", "duplicate"]


def test_event_scope_and_expiry():
    a, b, c, d = generate()[:4]
    edge = dict(
        a, type="relationship", event="edge", target="production", relation="depends_on"
    )
    del edge["data"]
    post([a, b, c, d, edge, dict(a, event="next", revision=2)])
    with db("north") as cn:
        assert "production" in {r["target"] for r in graph(cn, "archive", 1)["edges"]}
    post(
        [
            dict(
                edge,
                revision=2,
                expires=datetime.now(timezone.utc).isoformat(),
                event="expire",
            )
        ]
    )
    with db("north") as cn:
        assert "production" not in {
            r["target"] for r in graph(cn, "archive", 1)["edges"]
        }


def test_malformed():
    a = generate()[0]
    assert ingest("north", [dict(a, data={"encrypted": "accidental-value"})]) == [
        "invalid"
    ]


def test_rls_cursor_and_policy():
    from test_2 import client, headers
    from test_5 import findings

    a, b, c, d = generate()[:4]
    post(
        [
            dict(a, owner=None, data={"retention": 1}),
            b,
            dict(c, data={"limits": False}),
            d,
        ]
    )
    ingest("south", generate()[4:])
    assert {(f["rule"], f["status"]) for f in findings()} == {
        ("v1/retention", "open"),
        ("v1/encrypted", "unknown"),
        ("v1/owner", "open"),
        ("v1/limits", "open"),
    }
    cursor = ""
    ids = []
    while cursor is not None:
        page = client.get(
            "/v1/resources", params={"limit": 2, "cursor": cursor}, headers=headers()
        ).json()
        ids.extend(r["id"] for r in page["items"])
        cursor = page["cursor"]
    assert ids == ["archive", "billing", "production", "team"]
    with db("north") as c:
        for table in ("events", "resources", "visible", "edges", "outbox"):
            assert {
                r["tenant"] for r in c.execute(f"select distinct tenant from {table}")
            } == {"north"}


def test_expiry_and_review_separation():
    import pytest
    from fastapi import HTTPException
    from test_2 import client, headers
    from test_5 import change
    from test_7 import approved, run

    post([change(generate()[0], 2, False)])
    p = run("propose")
    url = "/v1/plans/" + p["id"] + "/review?proof=" + p["digest"]
    assert client.post(url, headers=headers()).status_code == 403
    assert client.post(url, headers=headers("south", "reviewer")).status_code == 409
    p = approved()
    with db("north") as c:
        c.execute("update plans set expires=now()-interval '1 minute'")
    with pytest.raises(HTTPException):
        run("apply", p)
