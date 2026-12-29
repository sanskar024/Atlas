def project(c, e, old, seq):
    if e.source == "tf":
        return
    if e.type == "relationship":
        links = [(e.relation, e.target, e.expires)]
    else:
        c.execute("delete from edges where id=%s and origin='snapshot'", (e.id,))
        data = getattr(e, "data", {})
        links = (
            []
            if e.type == "delete"
            else [("owned_by", e.owner, None)]
            + [(r, data.get(r), None) for r in ("depends_on", "deployed_in")]
        )
    for rel, target, expiry in links:
        if isinstance(target, str) and target != e.id:
            c.execute(
                "insert into edges values(%s,%s,%s,%s,%s,%s,%s) on conflict(tenant,id,target,relation,origin) do update set rev=excluded.rev,expires=excluded.expires",
                (
                    e.tenant,
                    e.id,
                    target,
                    rel,
                    e.revision,
                    expiry,
                    e.source if e.type == "relationship" else "snapshot",
                ),
            )


def graph(c, id, depth):
    rows = c.execute(
        """with recursive walk as (
    select id,target,relation,rev,array[id,target] path from visible where id=%s
    union all select v.id,v.target,v.relation,v.rev,path||v.target from walk w join visible v on w.target=v.id
    where cardinality(path)<=%s and not v.target=any(path))
    select distinct id,target,relation,rev from walk order by 1,2,3 limit 500""",
        (id, min(5, max(1, depth))),
    ).fetchall()
    return dict(
        edges=rows,
        as_of=c.execute("select max(rev) r from live where id=%s", (id,)).fetchone()[
            "r"
        ],
        lag=0,
    )


def neo4j(c, t, authorization):
    import httpx

    edges = c.execute("select id,target,relation,rev from visible").fetchall()
    statements = [
        {"statement": q, "parameters": {"tenant": t, "edges": edges}}
        for q in [
            "MATCH (n:Atlas {tenant:$tenant}) DETACH DELETE n",
            "UNWIND $edges AS e MERGE (a:Atlas {tenant:$tenant,id:e.id}) MERGE (b:Atlas {tenant:$tenant,id:e.target}) CREATE (a)-[:LINK {kind:e.relation,revision:e.rev}]->(b)",
        ]
    ]
    res = httpx.post(
        "http://127.0.0.1:7474/db/neo4j/tx/commit",
        headers={"Authorization": authorization},
        json={"statements": statements},
        timeout=4,
    ).raise_for_status()
    if res.json()["errors"]:
        raise RuntimeError("projection failed")
