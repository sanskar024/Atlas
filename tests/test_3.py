from test_2 import client, headers, post

from atlas.contract import generate
from atlas.db import db, verify


def test_history():
    e = generate()[0]
    d = dict(e, event="del", revision=4, type="delete")
    del d["data"]
    assert post(
        [e, d, dict(e, event="late", revision=2), dict(e, event="c", revision=4)]
    ) == ["accepted", "accepted", "late", "conflict"]
    assert not client.get("/v1/resources", headers=headers()).json()["items"]
    assert (
        len(client.get("/v1/resources/archive/history", headers=headers()).json()) == 3
    )
    with db("north") as c:
        assert verify(c)
