# Phase B1 validation - 2026-11-09

Follow-up 2026-11-10: pipeline formatting/ZIP portability are fixed, and the full
50-test backend suite passed again. All 46 pipeline tests now pass on Windows
and Linux. See the [follow-up report](PIPELINE_CLEANUP_AND_B1_RECHECK.md).
The original results below remain a historical record of the first B1 implementation.

B1 is implemented in the existing `backend/apps/market_data/` application and
applied to the existing PostgreSQL database. All 50 backend tests passed against
PostgreSQL 16.15 with Django 5.2.19/Python 3.12.16. F0 services remain healthy.
Work stops before the offline export bridge, importer and Market-data read APIs.

## Implemented models

Exactly the approved 13 concrete entities are registered:

`DataSource`, `MarketDataset`, `Geography`, `MarketMetric`, `MarketSeries`,
`DataArtifact`, `DatasetRelease`, `ReleaseArtifact`, `MarketObservation`,
`ImportRun`, `ValidationIssue`, `DatasetPublication`, `PublicationEvent`.

All documented fields, provenance/timing distinctions, JSONB metadata, relationships
and query indexes are represented. Observation values use `NUMERIC(24,8)`, with
model validation and a database check that rejects PostgreSQL numeric NaN as well
as nonfinite/out-of-range values. Source period bounds are nullable and ordered
when both exist. Missing values are not given a default observation value.

## Migrations, constraints and indexes

- `0001_initial.py`: 13 tables, protected relationships, field validation,
  checks, uniqueness and indexes. No data-seeding operations.
- `0002_integrity_guards.py`: eight PostgreSQL functions and 19 triggers for
  identity protection, same-dataset references, staging/finalization locking,
  immutable artifacts/snapshots, append-only events and deferred publication consistency.

Live schema inspection found **54 declared model constraints**, **six explicit query
indexes**, **98 PostgreSQL constraints including automatic PK/FK/field constraints**,
and **19 application integrity triggers**. Tests introspect every declared constraint
and all six query indexes, as well as the actual numeric precision/scale and the
two deferred constraint triggers.

Identity/uniqueness includes source/metric codes, `(source, dataset code)`, source
geography namespace/code/boundary version, both source and semantic series identities,
artifact SHA-256, per-dataset release fingerprints, release artifact role/position,
observations per release/series/date, and the publication's dataset primary key.
All FKs use Django `PROTECT` and PostgreSQL referential constraints.

The explicit query indexes are:

| Name | Fields |
| --- | --- |
| `series_metric_geo_idx` | metric, geography |
| `release_dataset_seen_idx` | dataset, first_seen_at |
| `observation_series_date_idx` | series, reference_date |
| `import_dataset_started_idx` | dataset, started_at |
| `issue_run_severity_idx` | run, severity |
| `event_dataset_time_idx` | dataset, activated_at, id |

## Actual verification

Commands ran from the root with the existing Compose project and persistent volume.
Synthetic records were created only in the isolated Django test database.

| Status | Check / commands | Actual result |
| --- | --- | --- |
| PASS | Preflight `docker compose config --quiet`, `docker compose ps -a`, `docker compose exec -T api python manage.py check`, `... migrate --check`, `python scripts/check_f0.py` | F0 already functional; API, proxy, PostgreSQL and pgAdmin connectivity passed. No blocking F0 infrastructure fix required. |
| PASS | `docker compose exec -T api python manage.py check` | No issues. |
| PASS | `docker compose exec -T api python manage.py makemigrations market_data` | Initial migration generated from actual models, with the path check folded in before any application. Custom guards added separately. |
| PASS | `docker compose exec -T api python manage.py makemigrations --check --dry-run` | No changes detected. |
| PASS | `docker compose exec -T api python manage.py test --noinput -v 1` | **50 tests passed in 7.049s**: 45 Market-data tests plus 5 foundation tests. |
| PASS | Fresh PostgreSQL migration execution | Test runner created `test_northstar` from scratch, applied all Django and both Market-data migrations, ran tests and destroyed only that test database. No SQLite used. |
| PASS | Model creation, field/unique/FK constraints | All entities created in synthetic tests; duplicate identities, missing parents, deletions and cross-dataset relationships rejected, including bulk/direct SQL paths. |
| PASS | Numeric, date and metadata tests | Decimal precision preserved; NaN/infinities/null/out-of-range numeric values and invalid dates/periods rejected; metadata object/size constraints enforced. Explicit finite zero remains valid. |
| PASS | Release/artifact/provenance tests | Multiple source artifacts and manifest/prepared roles supported; fingerprint/hash/role/position uniqueness and validation prerequisites enforced. Artifact and historical release deletion/mutation rejected. |
| PASS | Publication tests | One active pointer; pending/rejected and foreign-dataset candidates rejected; pointer/event timestamps and history chain consistent; earlier releases/observations retained after update/rollback fixtures. Events append-only. |
| PASS | Real commit/rollback and concurrency tests | Deferred checks rejected a pointer-only transaction at actual commit. Synthetic publication failure rolled back pointer/event together. Two concurrent publishers locked the existing dataset and produced one pointer with a coherent two-event history. |
| PASS | Migration reversal/reapplication with existing rows | In the test database only, reversed guards to `0001`, inserted historical-model fixtures, reapplied `0002`, verified row retention and guard enforcement; repeat migration plan empty. |
| PASS | `docker compose build api migrate` | Backend images built with the new model/migration files; pinned existing dependencies/runtimes retained. |
| PASS | `docker compose run --rm migrate` twice | Both migrations applied to the existing database; second run reported `No migrations to apply`. |
| PASS | `docker compose exec -T api python manage.py migrate --check` | Exit 0 on the upgraded application database. |
| PASS | `./scripts/start.ps1`, then `python scripts/check_f0.py` | Stack starts with completed migration job and healthy DB/API/frontend/pgAdmin; health/readiness, Vite proxy and pgAdmin authenticated DB connection pass. Import status remains `SYNC_NOT_IMPLEMENTED`. |
| PASS | Application row-count and schema inspection | All 13 Market-data tables contain **0 rows**. Auth user/group counts are unchanged from the pre-migration snapshot (0/0); no customer/simulation models were changed. |
| PASS | `python scripts/verify_packaged_data.py` before/after work | 107 preserved research/provenance files match recorded SHA-256; four documented incomplete fragments remain excluded; no failures. |
| PASS | v1 contract byte comparison | Manifest schema and observation column list remain identical to approved architecture section 12. |
| NOT RUN | Real dataset conversion/import, source acquisition, market HTTP APIs | Outside B1; no implementation, downloads or research-data insertion attempted. |
| NOT RUN | New pipeline/JS test run or frontend changes | These components were not modified by B1. F0's recorded Linux pipeline result is 46/46; its existing Windows ZIP-path failure is unchanged. |
| NOT RUN | Git tracked-file/history checks | `git status --short` attempted; extraction still has no Git repository. No `.git` was created or removed. |

During development, the first suite exposed a test assertion reading a reverse
relation cached by an unsaved invalid publication fixture. The test now queries
the database directly; the final full suite passes. No production market records
were created while resolving the test.

## Implementation choices and architecture alignment

No entity was omitted or added, and neither the approved architecture nor the
prepared-data contracts were changed. The selected database-level guards implement
the architecture's optional stronger enforcement of cross-row invariants.

These concrete lifecycle choices are stricter safeguards within the approved design:

- Source/dataset/metric/geography/series identities and release descriptors are
  immutable. Unit changes cannot silently reinterpret historical observations.
- Artifacts and release records are retained; finalized `validated` or `rejected`
  snapshots and their observations/artifact associations cannot be changed.
  Import attempts belong in `ImportRun`; revised preparation uses a new fingerprint.
- `validated` requires the matching manifest/prepared artifact kinds and timestamp.
  Full checksum/completeness/geography/source-quality verification remains B2's job.
- All JSON objects use a 16 KiB bound; Python checks additionally reject credential
  keys and nesting beyond eight levels. Large reports remain separate artifacts.
- Publication pointer and latest event must have the same release and activation
  timestamp at commit. Event chains must extend the previous history in order.
  Either pointer/event write order is supported inside one transaction.

The future publication service must acquire `select_for_update()` on the existing
dataset row before checking for an initial publication. Triggers use that same
parent lock, avoiding dependence on a publication row that may not yet exist.
Staging mutations lock release rows against concurrent finalization. Run provenance
is locked/checked when events are inserted. No application publication service or
rollback command is exposed by B1; the caller in tests is test-only.

## Files created and modified

Created:

- `backend/apps/market_data/models.py`
- `backend/apps/market_data/validators.py`
- `backend/apps/market_data/README.md`
- `backend/apps/market_data/migrations/__init__.py`
- `backend/apps/market_data/migrations/0001_initial.py`
- `backend/apps/market_data/migrations/0002_integrity_guards.py`
- `backend/apps/market_data/tests/__init__.py`
- `backend/apps/market_data/tests/helpers.py`
- `backend/apps/market_data/tests/test_models.py`
- `backend/apps/market_data/tests/test_postgres.py`
- `docs/implementation/B1_VALIDATION.md`

Modified:

- `backend/config/tests.py`: preserve the Customer/Simulation emptiness check;
  Market-data model-count checks now live with its database tests.
- `backend/README.md`, root `README.md`: current schema and verification guidance.
- `AGENTS.md`: replace only the obsolete F0 authorization/stop marker with the
  explicitly authorized B1 boundary; all other repository rules retained.

Ignored `.f0/` scratch files record pre/post row counts and schema inventory without
exporting records or credentials. No frontend code, Docker configuration, pipeline
source, research bytes, contracts or architecture reference files were modified.
No volumes were deleted or reset.

## Next-phase readiness and remaining limits

B1 is complete and ready for the separately authorized offline export bridge/B2
work. Stable identities, prepared versions, artifact associations, release
fingerprints, audit records and atomic publication constraints support the future
idempotent importer without changing `northstar-prepared-data/v1` or the approved
19-column observation contract. Research CSVs are still not import-ready.

There is no unresolved B1 test/database blocker. The existing Windows-only pipeline
ZIP-path issue, absent Git metadata, unavailable full Utah tax original and unverified
parcel eligibility remain documented limits. B1 does not certify any prepared bundle
or geographical eligibility and does not unblock tax publication. **No export bridge,
importer or subsequent phase was started.**
