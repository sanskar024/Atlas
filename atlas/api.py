import secrets, os, json, threading
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.concurrency import run_in_threadpool
from atlas.contract import generate, parse
from atlas.db import db, accept

app = FastAPI(title="Atlas")
secret = os.getenv("ATLAS_KEY") or secrets.token_hex(32)


def token(t, r):
    import hmac

    return hmac.digest(secret.encode(), f"{t}/{r}".encode(), "sha256").hex()


def auth(request: Request):
    for t in ("north", "south"):
        for r in ("operator", "viewer", "reviewer"):
            if secrets.compare_digest(
                request.headers.get("authorization", "").encode(),
                ("Bearer " + token(t, r)).encode(),
            ):
                return t, r
    raise HTTPException(401)


slots = threading.BoundedSemaphore(2)


def ingest(t, items):
    with db(t) as c:
        c.execute("insert into batches(tenant) values(%s)", (t,))
        receipts = []
        for raw in items:
            e = parse(raw)
            status = "invalid" if not e else "denied" if t != e.tenant else accept(c, e)
            if status in ("invalid", "conflict"):
                c.execute("insert into quarantine values(%s,%s)", (t, status))
            receipts.append(status)
        return receipts


@app.post("/v1/batches")
async def batches(request: Request, user=Depends(auth)):
    import asyncio

    if user[1] != "operator":
        raise HTTPException(403)
    if not slots.acquire(False):
        raise HTTPException(429)
    try:
        body = bytearray()
        async with asyncio.timeout(5):
            async for part in request.stream():
                body.extend(part)
                if len(body) > 262144:
                    raise HTTPException(413)
        items = json.loads(body)
        if not isinstance(items, list) or not 1 <= len(items) <= 100:
            raise HTTPException(422)
        return await run_in_threadpool(ingest, user[0], items)
    except (ValueError, RecursionError):
        raise HTTPException(400)
    except TimeoutError:
        raise HTTPException(408)
    finally:
        slots.release()


@app.get("/smoke")
def smoke():
    return {
        "tenant": "north",
        "resources": sum(e["tenant"] == "north" for e in generate()),
    }


if __name__ == "__main__":
    print(smoke())


@app.get("/v1/resources")
def resources(cursor: str = "", limit: int = 50, user=Depends(auth)):
    with db(user[0]) as c:
        rows = c.execute(
            "select body from resources where src in ('aws','k8s') and body->>'type'<>'delete' and (id||'/'||src)>%s order by id||'/'||src limit %s",
            (cursor, min(100, max(1, limit)) + 1),
        ).fetchall()
        more = len(rows) > min(100, max(1, limit))
        items = [r["body"] for r in (rows[:-1] if more else rows)]
        return {
            "items": items,
            "cursor": items[-1]["id"] + "/" + items[-1]["source"] if more else None,
        }


@app.get("/v1/resources/{id}/history")
def history(id: str, user=Depends(auth)):
    with db(user[0]) as c:
        return [
            r["body"]
            for r in c.execute(
                "select body from events where id=%s order by seq", (id,)
            )
        ]


@app.get("/v1/resources/{id}/dependencies")
def dependencies(id: str, depth: int = 3, user=Depends(auth)):
    from atlas.graph import graph

    with db(user[0]) as c:
        return graph(c, id, depth)


@app.get("/v1/findings")
def findings(user=Depends(auth)):
    with db(user[0]) as c:
        return c.execute(
            "select * from findings order by score desc,id,rule"
        ).fetchall()


@app.get("/v1/projections")
def projections(user=Depends(auth)):
    from atlas.projection import lag

    with db(user[0]) as c:
        return {
            name: dict(pending=n, stale=n > 0)
            for name in ("kafka", "clickhouse")
            for n in [lag(c, name)]
        }


@app.post("/v1/plans/{key}/{action}")
def transition(key: str, action: str, proof: str = "", user=Depends(auth)):
    from atlas.sandbox import step

    with db(user[0]) as c:
        return step(c, *user, action, key, proof)


@app.get("/v1/plans")
def plans(user=Depends(auth)):
    from atlas.sandbox import preview

    with db(user[0]) as c:
        return [
            preview(p) for p in c.execute("select * from plans order by expires desc")
        ]


@app.get("/v1/evidence")
def evidence(user=Depends(auth)):
    from atlas.worker import bundle

    return bundle(user[0])
