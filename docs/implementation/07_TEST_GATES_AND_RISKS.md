# 07 — Acceptance gates, evidence and unresolved risks

## Status vocabulary

- **PASS**: actually executed; command, exit code and relevant output supplied.
- **FAIL**: executed, failed; code/log/error supplied.
- **NOT RUN**: blocked by environment, dependency, or missing artifact; do not report as passed.
- **NOT IMPLEMENTED**: required task not yet implemented.
- **BLOCKED**: external data/access issue with known owner.

## Gates

| Gate | Evidence | Blocker severity |
|---|---|---|
| F0-A | `docker compose config` actual success, no unexpected secrets | block core startup |
| F0-B | PostgreSQL healthy + Django migration + `/api/health/` HTTP | block backend development |
| F0-C | Vite TypeScript build + browser-side `/api` proxy works | block root foundation completion |
| F0-D | pgAdmin reachable and DB connection verified | fix before F0 acceptance when environment supports |
| F0-E | `down`/up persistence test for isolated scratch record | block durability signoff |
| B1-A | 13 ORM models + constraints + migrations against real PostgreSQL | block importer |
| B2-A | JSON Schema/19-col parsing, reject hash/path/duplicate/units errors | block publication |
| B2-B | Idempotence, update/rollback, concurrent first publication | block production import |
| B2-C | No-data and corrupt-data start leave last valid release online | block startup sync enablement |
| B3-A | Published-only typed reads, correct geo/source/units, missing data status | block simulator integration |
| B6-A | **Offline-converted or separately supplied valid v1 export** validates and imports in real DB | cannot test on unconverted research CSVs |
| B6-B | Two supported starts, same bundle => no extra release/rows | require Docker + DB evidence |
| B6-C | Revise one dataset, preserve history; failed candidate retains active | require real-integrated tests |

## Unresolved external blockers

1. Bundled research manifest/CSV are incompatible with v1; generate a non-destructive offline v1 export from included prepared data (or use an already corrected release), and verify contract/quality/hashes before import.
2. Utah 2025 tax-area PDF original and five-county extraction missing; tax-area crosswalk missing. Exact property tax estimation blocked.
3. Southern cutoff is a latitude approximation; 13 municipal candidates and 52 boundary-crossing ZIP candidates need review. Address eligibility not certified.
4. ACS historical Census place boundaries may differ from current municipalities; preserve 90% MOE and survey vintage.
5. ZORI short histories restrict trend features. Full monthly 12-month YoY pairs must be 12 months apart; 13 contiguous points for a complete window.
6. CPI October 2025 missing; retain as missing (not zero).
7. Publisher redistribution and attribution terms require review before shipping public displays/downloads; noncommercial status does not grant blanket permission to scrape or redistribute.
8. Latest data cannot recreate historical real-time source vintages by itself; do not claim no look-ahead bias when publication snapshots aren't available.

## Avoid scope creep

No extra unrelated datasets, DB systems or job queues by default. Do not block the core backend on tax-area or exact address eligibility; expose explicit unavailability. No forecast integration, financial-engine claims or UI redesign in F0/B1/B2.
