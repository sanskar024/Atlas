import os, re
from pathlib import Path
from contextlib import contextmanager
import psycopg
from psycopg.types.json import Jsonb
from psycopg.rows import dict_row


def schema():
    name = os.getenv("ATLAS_SCHEMA", "atlas_demo")
    assert re.fullmatch("atlas_[a-z0-9]+", name)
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


@contextmanager
def db(t):
    with connect() as c:
        c.execute(f"set local role atlas_client; set local search_path={schema()}")
        c.execute("select set_config('atlas.tenant',%s,true)", (t,))
        yield c


def accept(c, e):
    row = c.execute(
        "insert into inbox(tenant,event,body) values(%s,%s,%s) on conflict do nothing returning seq",
        (e.tenant, e.event, Jsonb(e.model_dump(mode="json"))),
    ).fetchone()
    return "accepted" if row else "duplicate"


if __name__ == "__main__":
    migrate()
