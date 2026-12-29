# Local operations

## Run individual checks

In PowerShell set the environment in the same session, after starting the lab.

```powershell
$env:ATLAS_DB = "postgresql://postgres@127.0.0.1:55439/postgres"
$env:Path = "$PWD/.local;$env:Path"
uv run python -m atlas.api
uv run --all-extras pytest -q
uv run python -m atlas.rehearse
uv run python -m atlas.bench
```

Use `uv run python -m atlas.pages` to write numbered synthetic JSON. The collector accepts Resources, items[].spec or planned_values.root_module.resources[].values envelopes with normalized records. Start the API with the same ATLAS_KEY as the token issuer. Set ATLAS_TOKEN from `uv run python -m atlas.demo north operator`, then `go run ./collector fixtures/north 3`. Use a separate directory for every new export. Cursors refer to immutable pages. Retry the same command on interruption. An invalid page blocks advancement. No omission implies deletion.

## Optional profiles

Use dedicated local instances only. No profile is required by the console. See BUILD.md for Temporal and LangGraph. For ClickHouse initialize the disposable database with stream.sql. Kafka expects an atlas topic at 127.0.0.1:9092. Install the stream extra with `uv sync --extra stream`. Example for one page of up to 100 accepted state changes, using a configured shell and `uv run --no-sync python`:

```python
from atlas.db import db
from atlas.projection import replay, clickhouse, kafka_sender
with db("north") as c:
    print(replay(c, "north", "clickhouse", clickhouse))
with db("north") as c:
    print(replay(c, "north", "kafka", kafka_sender()))
```

Repeat until pending reaches zero. Failures keep the offset in dead_letters and leave the checkpoint behind it. Check service readiness before replaying. Use FINAL for ClickHouse deduplication. Kafka consumer code expects manual commits and a tenant-bound stream. Do not mix tenants in a consumer group. Secondary projections omit late historical events. The optional Neo4j helper replaces Atlas-labelled nodes for one tenant on a dedicated local instance. Never point it at shared data.

## Lifecycle and recovery

Use PostgreSQL 17 client utilities for backups. They are separate from the Windows embedded runtime. Stop writes first. In a configured shell run `pg_dump -Fc -n atlas_demo -f .local/atlas.dump "$ATLAS_DB"`. Keep backups outside Git. Restore only to a new disposable database on a separate port using `pg_restore --exit-on-error --no-owner --no-acl -d "$NEW_DB" .local/atlas.dump`. Set ATLAS_DB to the restored database, run `uv run python -m atlas.db`, then run the checks below. Keep the original environment intact until verification succeeds.

```python
from atlas.db import db, verify
for tenant in ("north", "south"):
    with db(tenant) as c:
        assert verify(c)
```

Upgrade with a separate checkout and a database copy. Install locked dependencies, rebuild the UI, run the migrations and compare digests. Phase 2 inboxes and pre-008 explicit relationships need a fresh fixture import to reconstruct provenance. Use a new schema such as atlas_replay and new fixture directories. Roll back by stopping the new server and reconnecting the previous checkout to its original database. Never apply an older schema over a newer one. If a sandbox job is interrupted, read its durable state and run the worker again. Re-propose when stale. Conditional rollback refuses changed copies.

## Package

After a clean commit run `npm run build` then `uv run python -m atlas.package`. The ignored release directory contains source, the static console, a collector for the current OS and SHA256SUMS. Compare with `Get-FileHash` or `sha256sum -c SHA256SUMS`. No local database, credentials or optional service binaries are included.
