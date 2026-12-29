# Release audit

|Phase|Evidence|Limits|
|---|---|---|
|0|tests/test_lab.py, README and BUILD.md|Loopback lab, Windows x64. WSL2 instructions untested.|
|1|schema-v1.json, manifest.json, tests/test_1.py and test_release.py|Only major version 1 and normalized synthetic identifiers. Checksums cover canonical arrays by tenant.|
|2|collector/main_test.go, tests/test_2.py, atlas/rehearse.py|HTTP rate-limit simulation and real local pages. No provider SDK.|
|3|tests/test_3.py, test_10.py and migrations|Rebuild compares canonical resource hashes. IDs must be unique per tenant across provider accounts. Keyset pages are not a frozen snapshot.|
|4|tests/test_4.py and test_release.py|Cycle suppression, deleted endpoint, expiry and tenant isolation. Max depth 5, result limit 500. Optional Neo4j export untested.|
|5|policy.rego, tests/test_5.py, test_7.py|Governed keys only. Affected services are direct dependants.|
|6|tests/test_6.py|Seeded encryption parity, failed delivery and retry with minor version. Live Kafka, ClickHouse, broker restart and high-load parity unverified.|
|7|tests/test_7.py and atlas/rehearse.py|Encryption template only. Stale revision returns 409. Failed verification restores the copy.|
|8|tests/test_8.py and test_optional.py|PostgreSQL restart across transactions, citations and Temporal sandbox loading. No external Temporal server run.|
|9|console.spec.ts, tests/test_9.py and dashboard.png|Chrome, 390px width and role boundary checks. Telemetry is process-local. Projection pending counts are a lag indicator, not a content comparison.|
|10|tests/test_10.py, tiny.md and tiny.json|Single writer timing, two-writer ordering check. Scale target unproven.|
|11|tools/lab.ps1, atlas/rehearse.py and CI workflow|Windows race runtime encountered a shadow-memory allocation error. Backup instructions remain unverified.|

## Release blockers

Treat this as a portfolio release candidate. No production release until authentication, tenant isolation under server compromise, rate limits, bounded history queries, secret handling and recovery have independent review. The test key issuer is a single trust domain. Live optional service parity, the heavy benchmark and disaster recovery are unverified. No performance SLA is supported.
