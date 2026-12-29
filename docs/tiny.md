# Tiny measurements

AMD64 Family 25 Model 80 Stepping 0, AuthenticAMD / 12 logical CPUs / 7.3 GiB RAM / Windows-10 build 10.0.26300

Revision f7a3cf0, dirty tree True. Seed 42, 40 resources, 120 edges. One writer, four warmup events in another tenant per fresh schema. In-process batches of ten. PostgreSQL on loopback. No HTTP or collector cost.

|Run|Seconds|Accepted|Events/s|Errors|Timeouts|Peak MiB|Ingest ms|Graph + policy ms|Total ms|Correct|
|---|---|---|---|---|---|---|---|---|---|---|
|1|5.9452|120|20.18|0|0|57.5|[79.554, 186.469, 186.469]|[66.235, 1361.173, 1361.173]|[159.807, 1542.265, 1542.265]|True|
|2|1.5754|120|76.17|0|0|57.5|[68.719, 184.084, 184.084]|[45.442, 56.482, 56.482]|[114.365, 236.7, 236.7]|True|
|3|1.8817|120|63.77|0|0|57.5|[69.609, 217.039, 217.039]|[44.376, 88.808, 88.808]|[118.126, 305.848, 305.848]|True|

Latency cells show batch p50, p95 and p99 with nearest ranks. Ingest is total batch wall time minus synchronous graph and policy work. It includes validation, connection and commit. The API acknowledges only after both stages complete. Peak is the cumulative Python process high-water working set on Windows or sampled RSS after each batch elsewhere, excluding PostgreSQL and OPA processes. Failed batches count every record as failed and stop the run. Timeouts are a subset of failures.

Goals only — 100,000 resources, 1 million edges, 5,000 events/s and under five seconds to updated findings. Run `uv run python -m atlas.bench` or opt in with `--scale`. Reproduce a projection outage with `uv run pytest tests/test_6.py`. The test exhausts retries, checks pending work and resumes with a new sender before comparing event IDs.
