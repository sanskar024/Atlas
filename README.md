# Atlas

[![Atlas checks](https://github.com/sanskar024/Atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/sanskar024/Atlas/actions/workflows/ci.yml)

**Atlas is a local cloud security lab for tracing configuration changes and testing fixes safely.** It combines a cloud inventory, a dependency graph and policy checks with an approval workflow. All infrastructure is synthetic. Atlas needs no cloud credentials and never executes Terraform.

In the sample environment, encryption is disabled on a storage resource called `archive`. Atlas shows when it changed, which rule failed and why the `billing` service is affected. An operator can propose a fix, a reviewer can approve it, and the operator can verify and roll back the change on a disposable copy.

[Quickstart](#quickstart) · [Try the demo](#try-the-demo) · [Architecture](#architecture) · [Test results](#test-results) · [Limitations](#limitations)

![Atlas dashboard showing the archive encryption finding, the affected billing service and a verified sandbox correction](docs/dashboard.png)

## What Atlas tracks

| Question | How Atlas answers it |
| --- | --- |
| What changed? | Compare resource revisions on the timeline. Late events stay in history without replacing newer state. |
| Who is affected? | Follow ownership, dependency and deployment links within a tenant. Findings list directly affected services. |
| Which policy failed? | Inspect evidence for storage encryption, owner tags, retention of at least 30 days and workload resource limits. Missing measurements appear as unknown. |
| Is the fix still valid? | Approval is tied to the tenant, resource revision, proposed change and expiry. A stale approval returns HTTP 409. |
| What happened during review? | Export a JSON evidence bundle with the change, rule version, approval history, verification outcome and hashes. |

## Quickstart

Start with Git, [uv](https://docs.astral.sh/uv/), Node.js 26 with npm, and Go 1.25 or newer. The project selects Python 3.11 through uv. Install Chrome for the browser test. First-time setup downloads dependencies and a checksum-verified Open Policy Agent (OPA) binary.

```sh
git clone https://github.com/sanskar024/Atlas.git
cd Atlas
```

Use a trusted, single-user development machine. The disposable PostgreSQL instance accepts local connections without a password. Keep the generated session tokens private.

### Windows x64

In PowerShell 7.4 or newer, run these commands in the same window. The script installs a local PostgreSQL runtime, builds the dashboard and loads two sample tenants. Docker is optional on Windows.

```powershell
./tools/lab.ps1 up
$env:ATLAS_KEY = uv run python -c "import secrets; print(secrets.token_hex(32))"
uv run python -m atlas.demo north operator
uv run python -m atlas.demo north reviewer
./tools/lab.ps1 serve
```

The two `atlas.demo` commands print the operator token first and the reviewer token second. Open [Atlas](http://127.0.0.1:8000) and enter the operator token. The [API explorer](http://127.0.0.1:8000/docs) runs on the same server.

When finished, press Ctrl+C and run the following commands. Shutdown preserves the generated database under `.local/`.

```powershell
./tools/lab.ps1 down
Remove-Item Env:ATLAS_KEY
```

### Linux x64 or WSL2

This path uses Docker for PostgreSQL. The WSL2 setup has not been independently verified. Run the commands in one shell.

```bash
export ATLAS_DB=postgresql://postgres@127.0.0.1:55439/postgres
export PATH="$PWD/.local:$PATH"
docker run --rm -d --name atlas-lab-pg --memory=384m \
  -p 127.0.0.1:55439:5432 -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17.5-alpine
uv sync --locked
uv run python -m atlas.opa
npm ci && npm run build
docker exec atlas-lab-pg pg_isready -U postgres
uv run python -m atlas.demo
export ATLAS_KEY="$(uv run python -c 'import secrets; print(secrets.token_hex(32))')"
uv run python -m atlas.demo north operator
uv run python -m atlas.demo north reviewer
uv run uvicorn atlas.api:app --host 127.0.0.1 --no-access-log
```

Open [Atlas](http://127.0.0.1:8000) with the first token. After pressing Ctrl+C, run `docker stop atlas-lab-pg` and `unset ATLAS_KEY`. Stopping the container removes its disposable database.

## Try the demo

A fresh installation has four resources in each tenant. Only `north` starts with an encryption finding.

1. **Trace the change.** Select `billing`, follow its dependency to `archive`, then move the timeline from revision 1 to 2. The `encrypted` field changes from `true` to `false`.
2. **Propose a correction.** Select **Acknowledge** and **Propose fix**. Compare the before and after values and expand the Terraform preview.
3. **Review the proposal.** Sign out using the top-right button. Sign in with the reviewer token, then select **Review** and **Approve**.
4. **Verify and restore.** Switch back to the operator, select **Apply**, then **Verify**. Export the evidence before selecting **Rollback**.

**Why is the original finding still open?** Verification changes only the sandbox copy. Atlas closes the source finding when a corrected observation arrives. The [automated rehearsal](atlas/rehearse.py) demonstrates that last step and also attempts to apply an outdated approval.

## Architecture

```mermaid
flowchart LR
    A["AWS, Kubernetes and Terraform JSON"] --> B["Go collector"]
    B --> C["FastAPI + Pydantic"]
    D["React + TypeScript"] <--> C
    C <--> E[("PostgreSQL")]
    C --> F["OPA policy checks"]
    C --> G["Sandbox worker"]
    G --> E
    E -.-> H["Optional Kafka and ClickHouse projections"]
```

- **Collection.** The [Go collector](collector/main.go) reads bounded pages of normalized JSON. It saves a cursor after successful receipts so an interrupted import can resume.
- **Inventory.** [PostgreSQL](sql/) stores event history, current resources, relationships, findings and approvals. A single transaction updates history and current state. Row-level security scopes queries to the authenticated tenant.
- **Policy evaluation.** [Python](atlas/policy.py) selects checks affected by a change, compares desired and observed fields and evaluates [versioned Rego rules](policy.rego). Stable fingerprints keep replayed findings from appearing twice.
- **Remediation.** The [sandbox](atlas/sandbox.py) reuses the ingestion and policy code inside a database savepoint, then rolls back the test writes. The review history and verification result remain available.
- **Dashboard.** The [React console](console.tsx) reads the FastAPI endpoints using viewer, operator or reviewer credentials. Optional projections can show pending work while the primary inventory is current.

See [engineering decisions](docs/BUILD.md) and [operations](docs/OPERATIONS.md) for optional Neo4j, Kafka, ClickHouse, Temporal and LangGraph profiles.

## Test results

The [release candidate CI run](https://github.com/sanskar024/Atlas/actions/runs/52614594598) passed 21 Python tests, the Go race detector on Linux, a Chrome workflow and an end-to-end collector rehearsal. The Windows setup and shutdown sequence was exercised twice.

On Windows, run `./tools/lab.ps1 check` after `up` and before `down`. For individual checks, use the configured database and OPA path from the [operations guide](docs/OPERATIONS.md).

```sh
uv run --all-extras pytest -q
go test ./...
go vet ./...
npm run build
uv run python -m atlas.browser
uv run python -m atlas.rehearse
```

The rehearsal imports both tenants twice through the Go collector and a temporary HTTP server. An excerpt from a successful run follows.

```text
north + south: 4 live resources and 1 desired snapshot each
v1/encrypted ['billing'] {'actual': False, 'desired': True, 'revision': 2}
stale approval rejected (409)
verified, rolled back, source restored
```

### Laptop benchmark

Each of three runs used one writer, 40 resources, 120 graph edges and 120 input events in batches of ten. The benchmark measures in-process ingestion, graph updates and policy checks. It excludes HTTP and collector time.

| Run | Events/s | Batch p95 | Receipt errors | Replay digest |
| --- | ---: | ---: | ---: | --- |
| 1 | 20.18 | 1,542 ms | 0 | Matched |
| 2 | 76.17 | 237 ms | 0 | Matched |
| 3 | 63.77 | 306 ms | 0 | Matched |

Reproduce the small workload with `uv run python -m atlas.bench`. See the [methodology](docs/tiny.md), [raw measurements](docs/tiny.json) and [earlier runs with competing compiler load](docs/concurrent.json).

## Limitations

Atlas is a portfolio release candidate for synthetic data. The 5,000 events/s target remains unmet, and the million-edge workload has not been measured. The sandbox currently supports only the storage encryption template. Live optional services and disaster recovery remain unverified. Local test identities share a signing key, so anyone with that key can issue both roles.

Read the [security boundaries](SECURITY.md) and [release audit](docs/AUDIT.md) before experimenting with the lab.

[Five-minute walkthrough](docs/DEMO.md) · [Phase-by-phase build log](docs/STATUS.md) · [Changelog](CHANGELOG.md)
