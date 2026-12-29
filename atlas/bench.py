"""Bounded deterministic workload. Never run against shared infrastructure."""

import json
import math
import os
import platform
import random
import subprocess
import sys
import uuid
from itertools import islice
from pathlib import Path
from time import perf_counter

import psutil
from psycopg.errors import QueryCanceled

from atlas.api import ingest
from atlas.contract import generate
from atlas.db import connect, db, migrate, schema, timing, verify


def dataset(n, fanout):
    rng = random.Random(42)
    template = generate()[0]
    for i in range(n):
        yield dict(
            template,
            id=f"r{i}",
            event=f"s{i}",
            owner=f"r{(i + 1) % n}",
            data=dict(template["data"], encrypted=bool(rng.getrandbits(1))),
        )
    for offset in range(2, fanout + 2):
        for i in range(n):
            e = dict(
                template,
                type="relationship",
                id=f"r{i}",
                event=f"link{i}-{offset}",
                relation="depends_on",
                target=f"r{(i + offset) % n}",
            )
            del e["data"]
            yield e


def percentiles(arr):
    a = sorted(arr)
    return (
        [round(a[math.ceil(q * len(a)) - 1], 3) for q in (0.5, 0.95, 0.99)] if a else []
    )


def run(n, fanout):
    os.environ["ATLAS_SCHEMA"] = "atlas_" + uuid.uuid4().hex
    migrate()
    try:
        ingest("south", generate()[4:])
        source = dataset(n, fanout)
        rows = []
        proc = psutil.Process()
        peak = 0
        errors = timeouts = accepted = 0
        start = perf_counter()
        while page := list(islice(source, 10)):
            stats = [0.0]
            token = timing.set(stats)
            begin = perf_counter()
            status = "ok"
            try:
                result = ingest("north", page)
                if result != ["accepted"] * len(page):
                    raise ValueError("unexpected receipt")
                accepted += len(page)
            except Exception as exc:
                errors += len(page)
                status = type(exc).__name__
                if isinstance(
                    exc, (TimeoutError, QueryCanceled, subprocess.TimeoutExpired)
                ):
                    timeouts += len(page)
            finally:
                timing.reset(token)
            elapsed = perf_counter() - begin
            rows.append(
                dict(
                    count=len(page),
                    status=status,
                    ingest_ms=round(1000 * (elapsed - stats[0]), 4),
                    projection_ms=round(1000 * stats[0], 4),
                    total_ms=round(1000 * elapsed, 4),
                )
            )
            mem = proc.memory_info()
            peak = max(peak, getattr(mem, "peak_wset", mem.rss))
            if errors:
                break
        seconds = perf_counter() - start
        with db("north") as c:
            actual = c.execute(
                "select (select count(*) from live) nodes,(select count(*) from visible) edges,(select count(*) from findings where status='open') alerts"
            ).fetchone()
            expected = sum(
                e["data"]["encrypted"] is False for e in islice(dataset(n, fanout), n)
            )
            correct = actual == dict(
                nodes=n, edges=n * (fanout + 1), alerts=expected
            ) and verify(c)
        return dict(
            seconds=round(seconds, 4),
            accepted=accepted,
            events_sec=round(accepted / seconds, 2),
            errors=errors,
            timeouts=timeouts,
            correct=correct,
            actual=actual,
            peak_mib=round(peak / 2**20, 2),
            percentiles={
                k: percentiles([r[k] for r in rows])
                for k in ("ingest_ms", "projection_ms", "total_ms")
            },
            batches=rows,
        )
    finally:
        with connect() as c:
            c.execute(f"drop schema {schema()} cascade")


def main():
    heavy = "--scale" in sys.argv
    n, fanout, repeats = (100000, 9, 1) if heavy else (40, 2, 3)
    name = "scale" if heavy else "tiny"
    rev = subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], text=True
    ).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"]))
    hardware = f"{platform.processor()} / {psutil.cpu_count()} logical CPUs / {psutil.virtual_memory().total / 2**30:.1f} GiB RAM / {platform.platform(terse=True)} build {platform.version()}"
    runs = [run(n, fanout) for _ in range(repeats)]
    raw = dict(
        machine=hardware,
        revision=rev,
        dirty=dirty,
        seed=42,
        resources=n,
        edges=n * (fanout + 1),
        concurrency=1,
        warmup=4,
        batch_size=10,
        runs=runs,
    )
    Path(f"docs/{name}.json").write_text(json.dumps(raw, indent=2) + "\n")
    lines = [
        f"# {name.title()} measurements",
        "",
        hardware,
        "",
        f"Revision {rev}, dirty tree {dirty}. Seed 42, {n} resources, {n * (fanout + 1)} edges. One writer, four warmup events in another tenant per fresh schema. In-process batches of ten. PostgreSQL on loopback. No HTTP or collector cost.",
        "",
        "|Run|Seconds|Accepted|Events/s|Errors|Timeouts|Peak MiB|Ingest ms|Graph + policy ms|Total ms|Correct|",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(runs, 1):
        parts = [
            i,
            r["seconds"],
            r["accepted"],
            r["events_sec"],
            r["errors"],
            r["timeouts"],
            r["peak_mib"],
            *r["percentiles"].values(),
            r["correct"],
        ]
        lines.append("|" + "|".join(map(str, parts)) + "|")
    lines.extend(
        [
            "",
            "Latency cells show batch p50, p95 and p99 with nearest ranks. Ingest is total batch wall time minus synchronous graph and policy work. It includes validation, connection and commit. The API acknowledges only after both stages complete. Peak is the cumulative Python process high-water working set on Windows or sampled RSS after each batch elsewhere, excluding PostgreSQL and OPA processes. Failed batches count every record as failed and stop the run. Timeouts are a subset of failures.",
            "",
            "Goals only — 100,000 resources, 1 million edges, 5,000 events/s and under five seconds to updated findings. Run `uv run python -m atlas.bench` or opt in with `--scale`. Reproduce a projection outage with `uv run pytest tests/test_6.py`. The test exhausts retries, checks pending work and resumes with a new sender before comparing event IDs.",
        ]
    )
    Path(f"docs/{name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12]))
    if any(r["errors"] or not r["correct"] for r in runs):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
