import uuid

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from atlas.contract import digest, parse
from atlas.db import accept


def require(ok):
    if not ok:
        raise HTTPException(
            409, "Invalid transition, stale revision or expired approval"
        )


def current(c, id):
    row = c.execute(
        "select body from live where id=%s and src='aws' for update", (id,)
    ).fetchone()
    require(row)
    return row["body"]


def preview(p):
    return dict(
        p,
        diff={"encrypted": {"before": False, "after": True}},
        snippet='resource "aws_s3_bucket_server_side_encryption_configuration" "demo" {\n  bucket = var.demo_bucket\n  rule {\n    apply_server_side_encryption_by_default {\n      sse_algorithm = "AES256"\n    }\n  }\n}',
    )


def step(c, t, role, action, key, proof):
    if role != ("reviewer" if action in ("review", "approve") else "operator"):
        raise HTTPException(403)
    c.execute("select pg_advisory_xact_lock(hashtext(%s))", (t,))
    actor = t + "/" + role
    if action == "propose":
        b = current(c, key)
        require(b["kind"] == "storage" and b["data"].get("encrypted") is False)
        id = uuid.uuid4().hex
        a = dict(
            b,
            data=dict(b["data"], encrypted=True),
            revision=b["revision"] + 1,
            event=id,
            type="change",
        )
        state = "proposed"
        c.execute(
            "insert into plans(tenant,id,resource,digest,before_doc,after_doc,state) values(%s,%s,%s,%s,%s,%s,%s)",
            (t, id, key, digest([t, b, a]), Jsonb(b), Jsonb(a), state),
        )
    else:
        id = key
        p = c.execute(
            "select *,expires>now() fresh from plans where id=%s for update", (id,)
        ).fetchone()
        require(
            p and proof == p["digest"] == digest([t, p["before_doc"], p["after_doc"]])
        )
        old = p["state"]
        copy = p["sandbox"]
        if action != "rollback":
            require(p["fresh"] and current(c, p["resource"]) == p["before_doc"])
        if action == "review" and old == "proposed":
            state = "reviewed"
        elif action == "approve" and old == "reviewed":
            p["reviewer"] = actor
            state = "approved"
        elif action == "apply" and old == "approved" and p["reviewer"]:
            copy = p["after_doc"]
            state = "applied_to_sandbox"
        elif action == "verify" and old == "applied_to_sandbox":
            require(copy == p["after_doc"])
            with c.transaction(force_rollback=True):
                require(accept(c, parse(copy)) == "accepted")
                ok = not c.execute(
                    "select 1 from findings where id=%s and rule='v1/encrypted' and status!='resolved'",
                    (p["resource"],),
                ).fetchone()
            state = "verified" if ok else "rolled_back"
            if not ok:
                copy = p["before_doc"]
        elif action == "rollback" and old in ("verified", "applied_to_sandbox"):
            require(copy == p["after_doc"])
            copy = p["before_doc"]
            state = "rolled_back"
        else:
            raise HTTPException(409)
        c.execute(
            "update plans set state=%s,reviewer=%s,sandbox=%s where id=%s",
            (state, p["reviewer"], Jsonb(copy), id),
        )
    c.execute("insert into audit values(%s,%s,%s,%s)", (t, id, actor, state))
    return preview(c.execute("select * from plans where id=%s", (id,)).fetchone())
