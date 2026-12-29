import json

import httpx


def lag(c, name):
    return c.execute(
        "select count(*) n from outbox where seq>coalesce((select seq from checkpoints where consumer=%s),0)",
        (name,),
    ).fetchone()["n"]


def replay(c, t, name, send):
    c.execute("select pg_advisory_xact_lock(hashtext(%s))", (t + name,))
    rows = c.execute(
        "select e.body,o.seq from outbox o join events e using(tenant,event) where o.seq>coalesce((select seq from checkpoints where consumer=%s),0) order by o.seq limit 100",
        (name,),
    ).fetchall()
    for i, r in enumerate(rows):
        for _ in range(3):
            try:
                send(r["body"])
                break
            except Exception:
                continue
        else:
            c.execute(
                "insert into dead_letters values(%s,%s,%s) on conflict do nothing",
                (t, name, r["seq"]),
            )
            return i
        c.execute(
            "delete from dead_letters where consumer=%s and seq=%s", (name, r["seq"])
        )
        c.execute(
            "insert into checkpoints values(%s,%s,%s) on conflict(tenant,consumer) do update set seq=excluded.seq",
            (t, name, r["seq"]),
        )
    return len(rows)


def kafka_sender():
    from confluent_kafka import Producer

    p = Producer(
        {
            "bootstrap.servers": "127.0.0.1:9092",
            "enable.idempotence": True,
            "message.timeout.ms": 3000,
        }
    )

    def send(e):
        result = []
        p.produce(
            "atlas",
            key=e["tenant"] + "/" + e["id"],
            value=json.dumps(e),
            on_delivery=lambda err, msg: result.append(err),
        )
        if p.flush(4) or result != [None]:
            raise RuntimeError("delivery failed")

    return send


def clickhouse(e):
    row = {k: e[k] for k in ("tenant", "event", "id", "revision", "observed")}
    httpx.post(
        "http://127.0.0.1:8123/",
        params={"query": "INSERT INTO atlas_events FORMAT JSONEachRow"},
        content=json.dumps(row),
        timeout=3,
    ).raise_for_status()


def consume(client, t):
    from atlas.api import ingest

    msg = client.poll(1)
    if msg is None:
        return
    if msg.error():
        raise RuntimeError("poll failed")
    if ingest(t, [json.loads(msg.value())])[0] in ("accepted", "late", "duplicate"):
        client.commit(message=msg, asynchronous=False)
