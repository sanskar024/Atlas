# Atlas

Atlas shows how a synthetic cloud configuration change affects a service. Track the event, inspect the policy evidence, obtain independent approval and test a correction on a disposable copy. The lab never contacts a cloud account or executes Terraform.

![Atlas inventory and verified sandbox review](docs/dashboard.png)

```mermaid
flowchart LR
  A[Generated AWS / Kubernetes / Terraform JSON] --> G[Go collector]
  G --> F[FastAPI and Pydantic]
  F --> P[(PostgreSQL events and inventory)]
  F --> O[OPA v1 rules]
  P --> E[Graph and findings]
  E --> F
  U[React and TypeScript] <--> F
  F --> S[Approval and sandbox verification]
  S --> P
  P -. outbox .-> X[Optional local projections]
```

## Quickstart

Use a disposable development machine with uv, Node 26, Go 1.25+ and Chrome. Run from the repository root. Allow network access for dependency installation. The default stack needs no Docker, cloud key or remote model on Windows. Use a trusted single-user machine because local PostgreSQL uses loopback trust.

### Windows x64, PowerShell 7.4+

```powershell
./tools/lab.ps1 up
./tools/lab.ps1 check
$env:ATLAS_KEY = uv run python -c "import secrets; print(secrets.token_hex(32))"
uv run python -m atlas.demo north operator
uv run python -m atlas.demo north reviewer
./tools/lab.ps1 serve
```

Open http://127.0.0.1:8000 and paste the operator token. Keep tokens private and out of transcripts. Use the top-right sign-out button to switch accounts. Stop with Ctrl+C, then run `./tools/lab.ps1 down` and `Remove-Item Env:ATLAS_KEY`. Shutdown preserves the generated database under .local. Reuse the same port for all four commands. The check uses separate disposable schemas.

### WSL2, Linux x64

Use a working Docker engine and Chrome installed in Linux. The isolated Postgres container is removed on stop. Use the same shell for all commands.

```bash
export ATLAS_DB=postgresql://postgres@127.0.0.1:55439/postgres
export PATH="$PWD/.local:$PATH"
docker run --rm -d --name atlas-lab-pg --memory=384m -p 127.0.0.1:55439:5432 -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17.5-alpine
uv sync --locked
uv run python -m atlas.opa
npm ci && npm run build
uv run python -m atlas.demo
uv run python -m atlas.rehearse
export ATLAS_KEY="$(uv run python -c 'import secrets;print(secrets.token_hex(32))')"
uv run python -m atlas.demo north operator
uv run python -m atlas.demo north reviewer
uv run uvicorn atlas.api:app --host 127.0.0.1 --no-access-log
# after Ctrl+C
docker stop atlas-lab-pg
unset ATLAS_KEY
```

## Verification

With ATLAS_DB and PATH set, run `uv run --all-extras pytest`, `go test ./...`, `go vet ./...`, `npm run build`, `uv run python -m atlas.browser` and `uv run python -m atlas.rehearse`. The last command compiles the collector and imports two fixture directories twice against a temporary HTTP server. It checks receipt deduplication, replay and stale approvals.

Recorded rehearsal output

```text
north + south: 4 live resources and 1 desired snapshot each
v1/encrypted ['billing'] {'actual': False, 'desired': True, 'revision': 2}
stale approval rejected (409)
verified, rolled back, source restored
[('aws', 1, True), ('tf', 1, True), ('aws', 2, False), ('aws', 3, False), ('aws', 4, True)]
```

The seeded dashboard intentionally shows an open finding after sandbox verification. Only a new observed event can close a source finding. The projection count sums undelivered records across two optional sinks.

## Measurements and limits

Three [tiny runs](docs/tiny.md) each processed 40 resources and 120 edges at 20.18–76.17 events/s. Each run measured 120 input events in batches of ten with one writer. [Raw timings](docs/tiny.json) separate synchronous graph and policy work from other ingest costs. HTTP and collector time are excluded. The [initial runs](docs/concurrent.json) overlapped a compiler build. Windows build 26300 identifies as Windows 11 Home through CIM despite Python reporting Windows 10.

The 5,000 events/s target is unmet. The million-edge preset has no measured result. Read [the release audit](docs/AUDIT.md) and [security limits](SECURITY.md) before use. No production credentials, public hosting or live remediation.

[Five-minute demo](docs/DEMO.md) · [Engineering decisions](docs/BUILD.md) · [Build log](docs/STATUS.md) · [Operations](docs/OPERATIONS.md) · [Changelog](CHANGELOG.md)
