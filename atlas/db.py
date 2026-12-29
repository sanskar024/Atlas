import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from time import perf_counter

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from atlas.graph import project


def schema():
    name = os.getenv("ATLAS_SCHEMA", "atlas_demo")
    if not re.fullmatch("atlas_[a-z0-9]+", name):
        raise ValueError("Invalid lab schema")
    return name


def connect():
    return psycopg.connect(
        os.environ["ATLAS_DB"],
        connect_timeout=3,
        options="-c statement_timeout=5000",
        row_factory=dict_row,
    )


def migrate():
    with connect() as c:
        n = schema()
        c.execute(f"create schema if not exists {n}; set search_path={n}")
        if not c.execute(
            "select 1 from pg_roles where rolname='atlas_client'"
        ).fetchone():
            c.execute("create role atlas_client nologin")
        c.execute("create table if not exists migrations(id text primary key)")
        for f in sorted(Path("sql").glob("*.sql")):
            if c.execute(
                "insert into migrations values (%s) on conflict do nothing returning id",
                (f.name,),
            ).fetchone():
                c.execute(f.read_text())
        c.execute(
            f"grant usage on schema {n} to atlas_client; grant select,insert,update,delete on all tables in schema {n} to atlas_client; revoke all on migrations from atlas_client; grant usage on all sequences in schema {n} to atlas_client"
        )

        c.execute("revoke update,delete on events,inbox from atlas_client")


@contextmanager
def db(t):
    with connect() as c:
        c.execute(f"set local role atlas_client; set local search_path={schema()}")
        c.execute("select set_config('atlas.tenant',%s,true)", (t,))
        yield c


timing = ContextVar("timing", default=None)


def accept(c, e):
    t = e.tenant
    c.execute("select pg_advisory_xact_lock(hashtext(%s))", (t,))
    body = e.model_dump(mode="json")
    row = c.execute(
        "insert into inbox(tenant,event,body) values(%s,%s,%s) on conflict do nothing returning seq",
        (t, e.event, Jsonb(body)),
    ).fetchone()
    if not row:
        same = c.execute("select body from inbox where event=%s", (e.event,)).fetchone()
        return (
            "duplicate"
            if same["body"] == body
            and c.execute(
                "select 1 from events where event=%s union all select 1 from aliases where event=%s",
                (e.event, e.event),
            ).fetchone()
            else "conflict"
        )
    src = (
        e.source if e.type != "relationship" else f"{e.source}/{e.relation}/{e.target}"
    )
    key = (e.id, src)
    old = c.execute(
        "select body,rev from resources where id=%s and src=%s", key
    ).fetchone()
    prior = c.execute(
        "select body from events where id=%s and src=%s and rev=%s", (*key, e.revision)
    ).fetchone()
    if prior:
        if dict(prior["body"], event=e.event) != body:
            return "conflict"
        c.execute("insert into aliases values(%s,%s)", (t, e.event))
        return "duplicate"
    seq = row["seq"]
    c.execute(
        "insert into events values(%s,%s,%s,%s,%s,%s,%s)",
        (t, e.event, *key, e.revision, seq, Jsonb(body)),
    )
    if old and old["rev"] > e.revision:
        return "late"
    c.execute(
        "insert into resources values(%s,%s,%s,%s,%s) on conflict(tenant,id,src) do update set rev=excluded.rev,body=excluded.body",
        (t, *key, e.revision, Jsonb(body)),
    )
    c.execute("insert into outbox values(%s,%s,%s)", (t, seq, e.event))
    start = perf_counter()
    project(c, e, old and old["body"], seq)
    from atlas.policy import update

    update(c, e, old and old["body"])
    if (stats := timing.get()) is not None:
        stats[0] += perf_counter() - start
    return "accepted"


def verify(c):
    import hashlib
    import json

    def stream(query, name):
        h = hashlib.sha256()
        with c.cursor(name=name) as cursor:
            cursor.itersize = 500
            cursor.execute(query)
            for row in cursor:
                h.update(json.dumps(row, sort_keys=True).encode() + b"\n")
        return h.digest()

    return stream(
        "select distinct on(id,src) body from events order by id,src,rev desc",
        "rebuilt",
    ) == stream("select body from resources order by id,src", "current_view")


if __name__ == "__main__":
    migrate()
