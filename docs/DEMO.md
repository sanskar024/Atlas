# Five-minute walkthrough

|Time|Action|Evidence|
|---|---|---|
|0–1 min|Run the quickstart and sign into north. Compare south using a south viewer token.|Four resources per tenant, only north has the deliberate change.|
|1–2 min|Select billing, follow depends_on to archive and slide between the two revisions.|The owner stays team. Encryption changes from true to false. The affected service is billing.|
|2–3 min|Acknowledge, propose the fix and expand the Terraform preview. Switch to reviewer, review and approve.|The preview is fixed text. An operator cannot review.|
|3–4 min|Switch back to operator, apply, verify, export evidence and roll back.|The copy changes. The source still reports its observed value.|
|4–5 min|Run `uv run python -m atlas.rehearse` against a configured lab database. Read the two histories.|Go imports two organizations. A second change invalidates approval. A new proposal verifies, the copy rolls back, and a final synthetic event restores the fixture.|

## Interview questions

**Why keep the outbox in PostgreSQL?** In atlas/db.py the outbox and resource row share a transaction. An aborted change cannot leak to a projection. A sender can still repeat a delivery after a crash, so downstream keys include tenant and event.

**What prevents stale approval?** atlas/sandbox.py locks the tenant and checks the saved document, digest, state and expiry before applying. The rehearsal sends another revision between approval and application and expects HTTP 409.

**How do you test a correction without changing history?** The sandbox stores a copy, calls the same ingestion and policy path inside a rollback-only savepoint and retains the verification outcome in its own audit trail.

## Résumé examples

- Built a Go, FastAPI and PostgreSQL inventory lab that imported two synthetic tenants and rejected a stale remediation approval in an end-to-end HTTP rehearsal.
- Measured 20.18–76.17 events/s across three single-writer trials of 120 events each with zero receipt errors and matching replay digests.
