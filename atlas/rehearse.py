"""Run real Go pages against a disposable API and rehearse an approval race."""

import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

import httpx

from atlas.contract import generate
from atlas.db import connect, db, migrate, schema, verify
from atlas.pages import write


def run():
    os.environ["ATLAS_SCHEMA"] = "atlas_" + uuid.uuid4().hex
    os.environ["ATLAS_KEY"] = secrets.token_hex(32)
    from atlas.api import token

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = str(s.getsockname()[1])
    migrate()
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "atlas.api:app",
            "--port",
            port,
            "--no-access-log",
        ]
    )
    try:
        with (
            tempfile.TemporaryDirectory() as tmp,
            httpx.Client(
                base_url="http://127.0.0.1:" + port, timeout=8, trust_env=False
            ) as api,
        ):
            for attempt in range(80):
                try:
                    if api.get("/smoke").is_success:
                        break
                except httpx.ConnectError:
                    time.sleep(0.15)
            else:
                raise RuntimeError("API unavailable")
            root = Path(tmp)
            write(root)
            binary = root / ("collector.exe" if os.name == "nt" else "collector")
            subprocess.run(
                ["go", "build", "-o", binary, "./collector"], timeout=150, check=True
            )
            for t in ("north", "south"):
                key = token(t, "operator")
                for _ in range(2):
                    subprocess.run(
                        [binary, root / t, "3"],
                        check=True,
                        timeout=25,
                        env=dict(os.environ, ATLAS_TOKEN=key, ATLAS_PORT=port),
                    )
                with db(t) as c:
                    assert c.execute("select count(*) n from events").fetchone()[
                        "n"
                    ] == 5 and verify(c)
            print("north + south: 4 live resources and 1 desired snapshot each")

            def request(path, role="operator", body=None, expected=200):
                res = api.request(
                    "GET" if body is None else "POST",
                    "/v1/" + path,
                    headers={"Authorization": "Bearer " + token("north", role)},
                    json=body,
                )
                assert res.status_code == expected, (path, res.status_code)
                return res.json()

            def edit(n, ok):
                e = generate()[0]
                assert request(
                    "batches",
                    body=[
                        dict(
                            e,
                            event="edit" + str(n),
                            revision=n,
                            data=dict(e["data"], encrypted=ok),
                        )
                    ],
                ) == ["accepted"]

            def action(p, name, status=200):
                return request(
                    "plans/" + p["id"] + "/" + name + "?proof=" + p["digest"],
                    "reviewer" if name in ("review", "approve") else "operator",
                    {},
                    status,
                )

            def approve():
                p = request("plans/archive/propose", body={})
                action(p, "review")
                return action(p, "approve")

            edit(2, False)
            (f,) = request("findings")
            assert f["services"] == ["billing"] and f["rule"] == "v1/encrypted"
            print(f["rule"], f["services"], f["evidence"])
            request("findings/" + f["fingerprint"] + "/ack", body={})
            stale = approve()
            edit(3, False)
            action(stale, "apply", 409)
            print("stale approval rejected (409)")
            fresh = approve()
            action(fresh, "apply")
            assert action(fresh, "verify")["state"] == "verified"
            assert action(fresh, "rollback")["state"] == "rolled_back"
            edit(4, True)
            assert request("findings")[0]["status"] == "resolved"
            print("verified, rolled back, source restored")
            print(
                [
                    (e["source"], e["revision"], e["data"]["encrypted"])
                    for e in request("resources/archive/history")
                ]
            )
            print(
                [
                    [a["state"] for a in p["transitions"]]
                    for p in request("evidence")["records"]
                ]
            )
    finally:
        server.terminate()
        server.wait(timeout=10)
        with connect() as c:
            c.execute(f"drop schema {schema()} cascade")


if __name__ == "__main__":
    run()
