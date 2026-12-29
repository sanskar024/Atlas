# Atlas engineering contract
Local synthetic data only. Never load cloud credentials or execute plans. Only reviewed source and synthetic examples are public. Use isolated local runtime directories and loopback ports. Target 8 GB RAM with two workers or fewer, small pages and optional integrations off. Test the invariant first, update STATUS with evidence and publish one checkpoint per phase.

Go reads bounded local exports. FastAPI validates untrusted records and authenticates the tenant before PostgreSQL transactions. React reads only through the API. Failed transactions roll back. Retries reuse event IDs. Secondary projections can lag and must report it. Quarantine stores reasons only. No production identity, account discovery, live changes or deployment.

## Decision 001
Keep events and the current view in one PostgreSQL transaction. This costs write throughput but a crash cannot leave a resource ahead of its history. Graph and trend stores can be rebuilt.
## Ranking
Encryption 5, retention under 30 days 4, workload limits 3, missing owner 2. Add 2 for private data and 1 for critical workloads. Compare governed keys only. Missing measurements stay unknown. Explicitly null owner means untagged.
## Workflow profiles
After review and approval, run `uv run python -m atlas.worker north PLAN_ID` twice for application and verification in separate transactions. GET /v1/evidence exports tenant-scoped evidence. The optional function summary(bundle, ids, graph=True) renders supplied references via LangGraph with no generation or network tools.
For a local Temporal development server on 7233 run `uv run --extra workflows python -m atlas.temporal serve`. In a second shell use the same prefix with `start north PLAN_ID` before approval then `signal north PLAN_ID` after approval. A signal only wakes the worker. PostgreSQL still checks approval. Use one worker profile per plan.
