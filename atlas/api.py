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
