# Atlas engineering contract
Local synthetic data only. Never load cloud credentials or execute plans. Only reviewed source and synthetic examples are public. Use isolated local runtime directories and loopback ports. Target 8 GB RAM with two workers or fewer, small pages and optional integrations off. Test the invariant first, update STATUS with evidence and publish one checkpoint per phase.

Go reads bounded local exports. FastAPI validates untrusted records and authenticates the tenant before PostgreSQL transactions. React reads only through the API. Failed transactions roll back. Retries reuse event IDs. Secondary projections can lag and must report it. Quarantine stores reasons only. No production identity, account discovery, live changes or deployment.

## Decision 001
Keep events and the current view in one PostgreSQL transaction. This costs write throughput but a crash cannot leave a resource ahead of its history. Graph and trend stores can be rebuilt.
## Ranking
Encryption 5, retention under 30 days 4, workload limits 3, missing owner 2. Add 2 for private data and 1 for critical workloads. Compare governed keys only. Missing measurements stay unknown. Explicitly null owner means untagged.
