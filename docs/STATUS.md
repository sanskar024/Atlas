# Verification log
0. Setup
1. Contracts
2. Collection
3. History
4. Graph
5. Policy
6. Incremental evaluation
7. Sandbox
8. Evidence
9. Console
10. Failures and performance
11. Release rehearsal


## 0 · Bootstrap Atlas
atlas/api.py and tests/test_lab.py. Missing module reproduced, then uv run pytest passed with a fixed four-item smoke sample. Replace it with generated data. Next: 1.

## 1 · Version the fixture contracts
atlas/contract.py, schema-v1.json and manifest.json. uv run python -m atlas.contract and uv run pytest passed after missing import. Allowlist strips unknown fields. Invalid records return None until intake persists the reason. Next: 2.

## 2 · Collect bounded pages with durable receipts
collector/, atlas/pages.py, api.py, db.py and sql/001.sql. Missing collect and token reproduced. go test ./... and uv run pytest passed against local PostgreSQL. Synthetic wrappers carry normalized records. A 429 stops the collector so a restart retries the unacknowledged page. Next: 3.

## 3 · Persist monotonic current state and immutable history
sql/002.sql, db.py, api.py. Missing verify then uv run pytest passed for late, delete, conflict and digest replay. Tenant advisory locks serialize writes. IDs must be unique per tenant and source across regions. Migration 002 assumes an empty phase 2 inbox. Next: 4.

## 4 · Traverse tenant-scoped dependency evidence
atlas/graph.py and sql/003.sql. Missing DB variable corrected, then missing edges reproduced. uv run pytest passed. Synchronous SQL projection has zero queue lag. Optional Neo4j export untested and requires an isolated disposable database. Next: 5.

## 5 · Detect policy violations and drift with OPA
policy.rego, atlas/policy.py and sql/004.sql. Missing findings endpoint then uv run pytest passed with OPA 1.4.2. Stable fingerprints preserve first seen across replay. Only direct services are listed. Next: 6.

## 6 · Reevaluate changed fields and replay the outbox
policy.py, projection.py and sql/005.sql. Fixed passing SQL row instead of body. uv run pytest passed for seeded parity, minor version, simulated outage and restart. Kafka and ClickHouse services untested. Next: 7.

## 7 · Bind reviews to expiring sandbox changes
sandbox.py and sql/006.sql. Missing step then uv run pytest passed for stale updates, separate transactions across apply and verify, failed verification and rollback. Only encryption is allowlisted. A rollback-only savepoint exercises real ingestion without changing the source. Next: 8.

## 8 · Resume sandbox work and export scoped evidence
atlas/worker.py, temporal.py and api.py. Missing worker reproduced. uv run --extra workflows pytest passed for restart, secret omission, citation fallback and Temporal sandbox preparation. Live Temporal server untested. Postgres holds the approval so signals cannot grant it. Next 9.

## 9 · Ship the role-aware inventory console
console.tsx, sql/007.sql, telemetry.py and console.spec.ts. Reproduced missing ack route. uv run ruff check atlas tests, uv run --extra workflows pytest, npm run build and uv run python -m atlas.browser passed with Chrome. Verified cross-tenant denial, review handoff, rollback and 390px width. In-memory telemetry stays local. Console loads up to 1000 resources. Next 10.

## 10 · Benchmark tiny inventory and exercise failure recovery
atlas/bench.py, tests/test_10.py and docs/tiny.{md,json}. Missing benchmark import then uv run --extra workflows pytest passed 16 tests. uv run python -m atlas.bench twice. First run with competing compiler load and sampled RSS archived as concurrent.json. Second set used cumulative Windows peak working set. Six runs had zero receipt errors and matching digests. The opt-in scale preset was not run. Next 11.

## 11 · Rehearse and package the Atlas release candidate
tools/lab.ps1, atlas/rehearse.py, atlas/package.py, CI, docs and sql/008.sql. Missing rehearsal reproduced. Fixed three failing cases involving event aliases, explicit edges and field types. In a disposable checkout ran lab.ps1 up, check and down twice on separate ports. Each passed 19 tests plus real Go HTTP collection and Chrome. Expanded suite then passed 21 tests with uv run --no-sync pytest. Ruff, Go vet, Go tests, npm production audit, uv pip check and OPA check passed. Windows Zig race build failed during ThreadSanitizer allocation. Linux race gate configured. See AUDIT.md for remaining limits. Separate local packaging keeps binary assets out of public Git history.
