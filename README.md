# Atlas
Synthetic inventory and policy lab. In PowerShell or WSL2 with uv, run `uv sync --locked`, `uv run python -m atlas.api` (north, 4 resources), `uv run pytest` and `uv run uvicorn atlas.api:app --host 127.0.0.1`. Open /docs. Stop with Ctrl+C. The environment is disposable. See docs/BUILD.md and docs/STATUS.md.
