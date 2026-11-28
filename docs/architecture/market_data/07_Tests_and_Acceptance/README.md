# 07 — Testing and acceptance criteria (revised)

Never claim a repository integration test passed until it has actually executed against the real project and PostgreSQL. Synthetic microfixtures are permitted only as **explicit tests**, never as downloaded market data. Live source downloads must not be required for local unit tests or CI.

## Test layers

1. Pure importer unit tests: manifest JSON schema, hashes, path and zip safety, date/Decimal/units, geo identity and quality gate.
2. PostgreSQL tests: migrations, unique keys, protected FKs, immutable release, concurrency, staged visibility, atomic publication and rollback.
3. CLI tests: `market_sync_prepared`, `market_import_prepared`, `market_status`, correct exit and structured results for NOOP/NO_INPUT/REJECTED.
4. Docker tests: cold boot, warm boot, restart, on-demand sync, storage persistence, missing ZIP, corrupt ZIP and preservation of last good data.
5. Actual prepared source integration: exact real files from external collection ZIP, with recorded SHA and quality counts. No fabricated replacements.

## Required test matrix

| Test | Scenario | Expected result |
|---|---|---|
| MD-001 | First valid prepared bundle | Import all declared eligible datasets and publish per dataset |
| MD-002 | Second import identical bundle | `NOOP`; identical active releases and row totals |
| MD-003 | Same raw bytes, updated preparation version | New candidate/version identity; revalidation, old release preserved |
| MD-004 | Corrupt prepared CSV/hash mismatch | Reject; active release unchanged |
| MD-005 | Manifest path traversal/symlink | Reject before opening outside root |
| MD-006 | Missing manifest on first boot | API starts, `NO_INPUT`, market status `not_ready` |
| MD-007 | Missing manifest after prior successful import | API uses previously published data, reports no input |
| MD-008 | Duplicate series/date or wrong unit | Reject candidate |
| MD-009 | Nonnumeric/NaN/infinite ZHVI, or nonpositive home value | Reject candidate |
| MD-010 | Legitimate zero economic rate | Accepted under metric-specific rule |
| MD-011 | Missing/internal period within established series | Source-specific policy warning/failure, never auto zero |
| MD-012 | New snapshot removes published geography/period | Reject or explicit controlled review, no silent regression |
| MD-013 | One bad dataset among several | Other independent valid datasets may publish; failures logged |
| MD-014 | Concurrent `market-sync` jobs | No duplicate rows, coherent pointer/event history |
| MD-015 | Crash during staging | No partial active release visible; retry safe |
| MD-016 | Crash during pointer transaction | Prior pointer persists; no stray event |
| MD-017 | Normal query requests unpublished release | Rejected/unavailable |
| MD-018 | Unsupported city/ZIP seeks metro data | No implicit substitute; explicit unavailable/fallback designation |
| MD-019 | Four-metro pinned historical Zillow fixture | 1,219 valid values, 65 leading missing if exact pinned original is supplied |
| MD-020 | Different/latest Zillow source release | Counts validated against actual release; not hardcoded to historic fixture |
| MD-021 | Source area permitted but region outside customer coverage | Research series may import with `research` scope; never activated as local customer estimate |
| MD-022 | Boot from DB without data | DB, API and frontend healthy; market-data unavailable status |
| MD-023 | `down` then `up` | DB and immutable artifacts persist |
| MD-024 | Every supported start script invocation | Sync attempted once per script invocation, including when app already running |
| MD-025 | On-demand sync of changed bundle | New valid version published without restarting app |
| MD-026 | Invalid bundle on restart | Existing validated data visible; warning logged |
| MD-027 | Restore DB and artifacts from backup | Known active version and referenced checksums available |
| MD-028 | Zip archive traversal/decompression attack | Reject safely; bounded extraction/size limits |
| MD-029 | Reported source publication time unknown | Persist NULL, not imputed retrieval date |
| MD-030 | One release with several source artifacts | Many `ReleaseArtifact` links, correct prepared/source provenance |

## Acceptance gates

- [ ] No duplicate acquisition pipeline or provider-source adapter in Django.
- [ ] Strict `northstar-prepared-data/v1` contract from section 12 used; hashes and geographic scope verified.
- [ ] Real source snapshots, missingness and provenance independently checked before publication.
- [ ] Missing numerical values are never transformed into zero observations.
- [ ] Re-import unchanged files does not duplicate MarketObservation or publication events.
- [ ] Atomic publishing and concurrency tests pass on PostgreSQL (not just SQLite).
- [ ] Docker starts without data or internet; the backend remains usable and reports market-data not-ready.
- [ ] External data pipeline remains independently executable and does not run in Django HTTP requests.
- [ ] Docker startup scripts trigger sync; an independent refresh command is documented.
- [ ] Named PostgreSQL + artifact volumes survive ordinary restarts; explicit backup/restore procedure exists.
- [ ] Real repo paths and versions confirmed in Phase 0; no assumptions dressed up as verified implementation.
- [ ] No unrelated Customer/Simulation migrations, no additional database or microservices.

## Real historical fixture expectations

User's **prior specific** ZHVI analysis was 4 metros x 321 monthly columns, Jan 2000–Sep 2026, with 1,219 observed cells and 65 leading gaps (Provo 4, Logan 61); no internal gaps, invalid numeric values or selected duplicates. These are **specific fixture regression targets**, not guaranteed properties of a later Zillow download. Test must first establish exact artifact identity/checksum before asserting these counts.

## Operational smoke sequence

1. `cp .env.example .env` (or platform equivalent), configure current project env.
2. Run `scripts/start.sh` or `scripts/start.ps1` with empty import drop; prove DB/API/React start and status is `not_ready`.
3. Add a **test prepared bundle** conforming to section 12; run `docker compose run --rm market-sync`.
4. Assert published series, full source/metric/geography metadata, artifact checksums and sorted observations.
5. Repeat import and startup; verify NOOP and unchanged counts.
6. Publish one deliberately revised **test** observation and see one new immutable release with diff event.
7. Attempt invalid hash and missing geography; confirm old publication survives.
8. `docker compose down`, then start again; confirm persistence.
9. Repeat with actual final Northstar prepared ZIP **when available**, recording real counts and test evidence.
