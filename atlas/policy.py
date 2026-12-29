import json
import subprocess
from functools import lru_cache

from psycopg.types.json import Jsonb

from atlas.contract import digest
from atlas.telemetry import traced


@lru_cache(maxsize=256)
def failed(payload):
    return json.loads(
        subprocess.run(
            [
                "opa",
                "eval",
                "--stdin-input",
                "-f",
                "raw",
                "-d",
                "policy.rego",
                "data.atlas.v1.failed",
            ],
            input=payload,
            text=True,
            capture_output=True,
            check=True,
            timeout=5,
        ).stdout
    )


@traced("policy")
def evaluate(c, t, id, only=None):
    row = c.execute("select body from live where id=%s", (id,)).fetchone()
    if not row:
        c.execute("update findings set status='resolved' where id=%s", (id,))
        return
    obj = row["body"]
    d = obj["data"]
    keys = ["owner"] + {
        "storage": ["encrypted", "retention"],
        "service": ["limits"],
    }.get(obj["kind"], [])
    values = {k: d[k] for k in keys if k in d}
    values["owner"] = obj["owner"]
    errors = failed(json.dumps(values, sort_keys=True))
    desired = c.execute(
        "select body->'data' d from resources where src='tf' and id=%s", (id,)
    ).fetchone()
    plan = (desired or {}).get("d") or {}
    services = [
        r["id"]
        for r in c.execute(
            "select distinct v.id from visible v join live l using(id,tenant) where v.target=%s and l.body->>'kind'='service' order by 1",
            (id,),
        )
    ]
    for k in keys:
        if only is not None and k not in only:
            continue
        actual = values.get(k)
        status = (
            "unknown"
            if k != "owner"
            and (actual is None or (k == "retention" and type(actual) is not int))
            else "open"
            if k in errors or (k in plan and actual != plan[k])
            else "resolved"
        )
        fp = digest([t, id, k])
        score = (
            {"encrypted": 5, "limits": 3, "owner": 2, "retention": 4}[k]
            + 2 * (d.get("classification") == "private")
            + int(d.get("critical") is True)
        )
        evidence = Jsonb(
            dict(actual=actual, desired=plan.get(k), revision=obj["revision"])
        )
        if status == "resolved":
            c.execute(
                "update findings set status='resolved',last_seen=now(),evidence=%s where fingerprint=%s and status!='resolved'",
                (evidence, fp),
            )
        else:
            c.execute(
                """insert into findings values(%s,%s,%s,%s,%s,%s,%s,%s,%s)
            on conflict(tenant,fingerprint) do update set evidence=excluded.evidence,services=excluded.services,owner_name=excluded.owner_name,score=excluded.score,status=excluded.status,last_seen=now()""",
                (
                    t,
                    fp,
                    id,
                    "v1/" + k,
                    evidence,
                    Jsonb(services),
                    obj["owner"],
                    score,
                    status,
                ),
            )


def update(c, e, old):
    a = (old or {}).get("data", {})
    b = getattr(e, "data", {})
    diff = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
    if old and e.owner != old["owner"]:
        diff.add("owner")
    full = (
        not old
        or e.type in ("delete", "relationship")
        or old["type"] == "delete"
        or diff & {"critical", "classification"}
        or old["kind"] != e.kind
    )
    if full or diff & {"owner", "limits", "retention", "encrypted"}:
        evaluate(c, e.tenant, e.id, None if full else diff)
    for target in {
        a.get("depends_on"),
        b.get("depends_on"),
        getattr(e, "target", None),
        old and old["owner"],
        e.owner,
        a.get("deployed_in"),
        b.get("deployed_in"),
    }:
        if target and (full or diff & {"depends_on", "deployed_in", "owner"}):
            evaluate(c, e.tenant, target)
