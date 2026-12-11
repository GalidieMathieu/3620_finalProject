# Architecture rules

Browser → Django serializers/views → domain services → PostgreSQL/PostGIS.
The external pipeline produces versioned local files; Django independently verifies
them before import. Collection does not run in requests, migrations or startup.

| Owner | Responsibility | Boundary |
| --- | --- | --- |
| Customer | Session and private financial foundations | Owner-scoped facts; full onboarding remains outside this task |
| Simulation | Decimal monthly engine, comparisons, frozen scenarios/results | Use Market-data services; React cannot reproduce the engine |
| Market-data | Provenance, geography, import, publication, reference queries | Research/import status alone cannot authorize customer use |
| Pipeline | Source bytes, preparation, quality reports | No Django coupling or implicit publication |
| React | Draft interaction and display | One client/theme/shell; typed API results |

Canonical schema: [PostgreSQL architecture](../architecture/postgre/README.md).
Import baseline: [v1 contract](../../contracts/v1/README.md); SQL-ready and spatial
contracts remain separate. Interface authority: [Simulation API](../architecture/simulation/README.md),
its serializers/URLs and [frontend guide](../architecture/simulation/FRONTEND_INTEGRATION.md).
Resolve discrepancies explicitly rather than inventing compatibility.

Keep one owner for each React draft and server result. Derive display state from
props or current state and avoid effects that keep duplicate copies in sync.
Use typed props, clean up stale requests and extract responsibilities when callers
share them. For a composition problem, consult the relevant React 18-compatible
rule in the Vercel composition skill.

Keep calculations in finance.py/engine.py/rental.py and orchestration in services.
Use deterministic versioned snapshots and immutable source identity. Validate unit,
period, geography and missingness before consuming a reference. Equal-resource
comparisons must expose incompatible assumptions.

No microservices, alternative database, duplicate API client or broad rewrite.
ADRs record context, alternatives, decision, consequences and verification; preserve
existing ERDs and historical records. Migration safety includes retained-volume
protection, lock/resource review and tested recovery, not just generated SQL.
