import pytest
from fastapi import HTTPException
from test_2 import post
from test_5 import change

from atlas.contract import generate
from atlas.db import db
from atlas.sandbox import step


def run(action, p=None):
    with db("north") as c:
        return step(
            c,
            "north",
            "reviewer" if action in ("review", "approve") else "operator",
            action,
            p["id"] if p else "archive",
            p["digest"] if p else "",
        )


def approved():
    p = run("propose")
    run("review", p)
    return run("approve", p)


def test_fix():
    a = generate()[0]
    post([change(a, 2, False)])
    p = approved()
    post([change(a, 3, False)])
    with pytest.raises(HTTPException):
        run("apply", p)
    p = approved()
    assert run("apply", p)["state"] == "applied_to_sandbox"
    assert run("verify", p)["state"] == "verified"
    assert run("rollback", p)["state"] == "rolled_back"


def test_failed_verification():
    a = generate()[0]
    post([change(a, 2, False), dict(change(a, 2, False), source="tf", event="desired")])
    p = approved()
    run("apply", p)
    assert run("verify", p)["state"] == "rolled_back"
