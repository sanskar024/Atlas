param([ValidateSet("up","down","check","serve")][string]$Action="up",[int]$Port=55439)
$ErrorActionPreference="Stop"
$PSNativeCommandUseErrorActionPreference=$true
Set-Location "$PSScriptRoot/.."
if($Port -lt 1024 -or $Port -gt 65535){throw "Invalid port"}
$env:ATLAS_DB="postgresql://postgres@127.0.0.1:$Port/postgres"
$env:Path="$PWD/.local;$env:Path"
$pg="$PWD/tools/pg/node_modules/@embedded-postgres/windows-x64/native/bin"
$data="$PWD/.local/pg-$Port"
if($Action -eq "down"){
    if(Test-Path "$data/postmaster.pid"){& "$pg/pg_ctl.exe" -D $data -m fast -w stop}
    return
}
if($Action -eq "up"){
    uv sync --locked
    uv run --no-sync python -m atlas.opa
    npm ci --no-fund --no-audit
    npm run build
    if(!(Test-Path "$pg/pg_ctl.exe")){npm ci --ignore-scripts --prefix tools/pg --no-audit --no-fund}
    if(!(Test-Path "$data/PG_VERSION")){& "$pg/initdb.exe" -D $data -U postgres -A trust -E UTF8 --locale=C}
    if(!(Test-Path "$data/postmaster.pid")){& "$pg/pg_ctl.exe" -D $data -l "$PWD/.local/pg-$Port.log" -o "-p $Port -h 127.0.0.1 -c shared_buffers=32MB -c max_connections=20" -w start}
    uv run --no-sync python -m atlas.demo
    return
}
if($Action -eq "check"){
    uv run --locked --all-extras pytest -q
    uv run --no-sync python -m atlas.rehearse
    uv run --no-sync python -m atlas.browser
    return
}
if(!$env:ATLAS_KEY){throw "Set a temporary ATLAS_KEY in this shell first"}
uv run --no-sync uvicorn atlas.api:app --host 127.0.0.1 --port 8000 --no-access-log
