# Safety boundaries

Use only synthetic data on a trusted, single-user lab computer. A local user can reach the trust-authenticated disposable database. The bootstrap connection is privileged and the application switches to a restricted role inside each transaction. Row policies guard against missing tenant predicates. They cannot protect against a compromised server or administrator.

Tokens are temporary test identities. Operator and reviewer tokens are separate, but anyone controlling the local key can mint both. Production needs managed identity, separate people, key rotation, TLS, an unprivileged connection pool, independent audit retention, stricter rate limits and backups tested against a recovery objective.

Only generated IDs and allowed fields belong here. Never submit credentials even in visible fields, names or tags. The collector accepts normalized JSON envelopes, not arbitrary provider exports. Logs, screenshots and evidence can reveal supplied metadata. Keep the optional services on loopback. Inspect exported files before sharing.

Terraform output is read-only reference material. Verification uses a database savepoint and a disposable JSON copy. No provider calls, shell evaluation of plans or live repair are supported.

Report issues privately to the maintainer using GitHub private reporting if enabled. Omit secrets and real infrastructure details.
