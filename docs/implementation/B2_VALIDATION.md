# Phase B2 — importer and publication validation

Validation date: 2026-11-11. Work was performed in the existing project root.
The approved architecture remains under `docs/architecture/market_data/` and the
unchanged import contracts under `contracts/v1/`. No repository reorganization,
provider downloads, collector changes or preparation reruns were performed.

## Implemented behavior

- Local JSON Schema/version validation, exact 19-column CSV parsing, safe bounded
  no-follow reads, SHA-256 verification and immutable content-addressed snapshots.
- Independent approved product/scope, geography, native unit/frequency/period,
  finite Decimal, source-series, metadata, duplicate, quality and completeness checks.
- Protected source/metric/geography/series/artifact registration, transactional
  batched staging, immutable validated releases and durable import/issue audits.
- Dataset advisory locks, catalog transaction locks and parent-row publication
  locks. Active pointer and append-only event commit atomically. Failed candidates
  preserve the previous active release; validated unpublished candidates can retry.
- Stable provenance-aware fingerprints, repeated-import `NOOP`, historical release
  retention, independent dataset failures and explicit coverage-loss review.
- `market_sync_prepared`, `market_import_prepared` alias and `market_status`.
- Optional Compose `market-sync` service, read-only local input and persistent
  artifact volume. PowerShell/Bash wrappers synchronize after core health checks.

Operations, exit codes, lifecycle, recovery and limits are documented in
[`backend/apps/market_data/IMPORTER.md`](../../backend/apps/market_data/IMPORTER.md).

## Verified B1/B1.5 integration defect

The approved B1 column was `NUMERIC(24,8)` while 51,590 B1.5 Zillow values require
more than eight decimal places; the observed maximum was 13 decimal places.
Silently rounding those values would violate exact prepared-data preservation.
Migration `0003_exact_observation_precision` widens the existing column to
`NUMERIC(34,18)` and its finite bound, retaining the original 16-digit integer
range. It creates no new entity or relationship and changes no data contract.

The importer rejects values exceeding that exact precision/range before staging,
including tiny exponents that could otherwise underflow to zero. Migration tests
verify existing eight-place values survive and that reversal refuses lossy values.
All original research decimals and source bytes remain unchanged.

## Executed checks

| Check | Result | Actual evidence |
| --- | --- | --- |
| Backend image builds: `docker compose build api migrate market-sync` | PASS | Final backend code/contracts included; pinned JSON Schema dependencies installed |
| `python manage.py check` in Docker | PASS | No issues |
| `python manage.py makemigrations --check --dry-run` | PASS | No changes detected |
| Migration service / `python manage.py migrate --noinput` | PASS | Precision migration applied; subsequent runs report no pending migrations |
| `python manage.py test --noinput -v 1` against PostgreSQL | PASS | **96 tests**, final run 34.182 seconds; isolated `test_northstar` created and destroyed |
| Actual first synchronization, `docker compose run --rm market-sync` | PASS | 11 `PUBLISHED`, 2 expected blocked entries, exit 0; 117.98 seconds including Compose overhead |
| Actual repeated synchronization | PASS | 11 `NOOP`, 2 expected blocked entries, exit 0; 36.25 seconds including Compose overhead |
| Complete read-only prepared/published comparison | PASS | Every value, period, observation metadata and geography/series definition matched; all 68 directly referenced input paths verified |
| Retained artifact bytes | PASS | All 63 registered immutable artifacts matched recorded SHA-256 and byte size |
| PowerShell startup: missing / invalid / unchanged input | PASS | `NO_INPUT` / `REJECTED` / `NOOP`; wrapper exit 0; API ready; market/publication/auth state unchanged |
| Git Bash startup: missing / invalid / unchanged input | PASS | Same three outcomes and unchanged state; literal `/imports` preserved with `MSYS_NO_PATHCONV` |
| Plain Compose behavior | PASS | Core startup before explicit first sync left market tables empty despite the available real bundle; synchronization requires wrapper or explicit service |
| `python scripts/check_f0.py --restart-persistence` | PASS | Real Compose down/up without volume deletion; PostgreSQL/artifact probes survived; API, frontend/proxy and authenticated pgAdmin connection passed before/after; probes cleaned up |
| Real data after restart and another sync | PASS | Another 11 `NOOP`; complete comparison again passed for all 56,969 rows and artifact bytes; pre/post counts and exact active release IDs unchanged |
| Windows pipeline tests from `data_pipeline/` | PASS | **81 tests**, 11.24 seconds; no collection/preparation runs |
| Pipeline formatting, `black --check data_pipeline` | PASS | 30 Python files unchanged |
| Importer/test/script formatting and syntax | PASS | 23 files unchanged by Black check; `compileall -q backend scripts` passed |
| Frontend `npm run typecheck` | PASS | Existing TypeScript checks passed |
| Frontend `npm run build` | PASS | Vite built 26 modules |
| Frontend `npm audit --audit-level=low` | PASS | 0 vulnerabilities |
| Backend `python -m pip check` | PASS | No broken requirements |
| Source integrity, `python scripts/verify_packaged_data.py` | PASS | 107 preserved files unchanged; 4 previously excluded incomplete fragments |
| Approved machine-readable contracts | PASS | Manifest schema and exact observation header byte-identical to approved architecture section 12 |
| Isolated image checks with `--network none` | PASS | No research/imports/secrets in application images; backend liveness works with no DB/network/datasets |

All checks above were executed in this workspace. No acceptance result is inferred
from earlier phase reports. The pre-existing `contracts/v1/README.md` is a short
repository wrapper and differs from the architecture chapter README; the actual
schema/header copies are identical and were not modified.

The automated suite covers malformed/unsupported manifests, duplicate JSON keys,
missing or corrupt prepared/source files, traversal, absolute paths, symlink files
and parents, rejected archives, byte/row limits, incorrect headers, invalid dates,
missing/nonfinite/unrepresentable values, zero preservation, wrong units/frequency/
methodology, malformed/credential metadata, unknown geography, quality/count failures,
incomplete snapshots, first/repeated/corrected imports, multiple source artifacts,
multiple providers, mixed valid/invalid datasets, blocked tax, failed staging,
failed publication rollback/retry, explicit reviewed rollback and concurrent imports.
It also retains all B1 schema, SQL constraint/trigger, deferred commit and migration
tests. Geographic tests separate city display from address eligibility and retain
ZIP uncertainty and Logan research-only flags. Synthetic fixtures never enter the
application database.

The first development test run had three failures: two diagnostic codes were
swallowed because the rejection exception inherited `ValueError`, and one fixture
still wrote a failed quality flag. These were corrected; the final suite passes.
An initial pipeline invocation from the repository root failed collection because
`northstar_data` was not on its module path; the documented invocation from
`data_pipeline/` passes. A relative Windows `compose run -v` verification mount
did not expose the script; the documented absolute mount succeeds. These failed
attempts are not counted as successful checks.

## Real prepared-data integration

Input: existing `market_import_drop/manifest.json`, selecting
`releases/v1-a56128014a0f8cb65fe43d89/`. Only this approved derivative was imported;
the original research manifest was not substituted for the v1 contract.

The application market tables were confirmed empty before the first import.

| Dataset | Published observations | Result |
| --- | ---: | --- |
| ACS 2024 five-year four full counties | 24 | PASS |
| ACS 2024 five-year approved places | 403 | PASS |
| FHFA metro all-transactions NSA, 1995Q1=100 | 728 | PASS |
| FHFA state all-transactions NSA, 1980Q1=100 | 0 | BLOCKED: unapproved statewide scope |
| FRED CPIAUCSL | 956 | PASS |
| FRED MORTGAGE30US | 2,902 | PASS |
| Zillow ZHVI city | 18,895 | PASS |
| Zillow ZHVI metro | 1,219 | PASS |
| Zillow ZHVI ZIP | 25,304 | PASS |
| Zillow ZORI city | 2,498 | PASS |
| Zillow ZORI metro | 479 | PASS |
| Zillow ZORI ZIP | 3,561 | PASS |
| Utah tax area 2025 | 0 | BLOCKED: incomplete source/mapping |
| **Total** | **56,969** | **11 complete published datasets** |

The resulting catalog has 230 geographic identities, 707 series, 63 unique
artifacts, 11 validated releases, 11 publication pointers and 11 publication events.
Per-scope observation totals are 50,685 local, 2,426 research metros and 3,858
national benchmarks. Source IDs, unknown historical boundary versions, city/ZIP
review metadata, ACS survey periods, source-native units and housing segments remain
distinct. No address eligibility is inferred. The inherited partial Morgan tax
excerpt produces no tax observations. Missing/excluded research rows remain in QA.

Exact comparison used `scripts/verify_market_import.py`, with an absolute read-only
script mount. It checks every active row, not a sample, and verifies both declared
input hashes and retained artifact bytes. `scripts/check_b2.py` independently
compares catalog/observation/event counts and exact active release IDs around every
startup case. Audit/check timestamps intentionally change on eligible sync attempts;
historical data, artifacts and publication events do not duplicate.

## Changed implementation files

- `backend/apps/market_data/prepared_import/`: manifest/fingerprint, safe artifacts,
  approved policies, CSV/Decimal reading, independent validation, staging and sync.
- `backend/apps/market_data/services/publication.py`: atomic publication/recovery.
- `backend/apps/market_data/management/commands/`: sync, import alias and status.
- `backend/apps/market_data/models.py` and `migrations/0003_exact_observation_precision.py`:
  exact precision fix; existing entities/relationships retained.
- `backend/apps/market_data/tests/`: synthetic bundle helper, importer/geography/
  transaction tests and updated PostgreSQL precision/migration checks.
- `backend/config/settings.py`, `backend/requirements.txt`, `docker/backend.Dockerfile`,
  `.dockerignore`, `compose.yaml`, `.env.example`: local contract/limit settings,
  pinned validator dependencies, contract-only image copy and one-shot service.
- `scripts/start.ps1`, `scripts/start.sh`, `scripts/check_b2.py`,
  `scripts/verify_market_import.py`: startup and repeatable integration verification.
- Root/backend/market-data/pipeline READMEs, `AGENTS.md`, implementation entry point,
  importer operations and this evidence report: current B2 boundary and operations.

No pipeline Python files, original data/QA, machine-readable contracts, approved
architecture files or frontend source/package files were modified for B2. Private
Docker volumes now hold the explicitly authorized real releases and retained bytes.

## Remaining operational boundaries

Only unpacked v1 CSV bundles and the explicitly approved product definitions are
supported. New datasets/methodologies require reviewed policies. Missing source
bytes remain explicit external-retention provenance. Automatic archive extraction,
artifact garbage collection, scheduling and a rollback CLI are not implemented.
The app remains the existing local development Compose stack. Existing source
geometry does not certify parcel eligibility. Tax and statewide FHFA remain blocked.

No Market-data REST endpoints, full frontend, customer/simulation engine, forecasting,
scrapers or new external collectors were implemented. **Stop after B2; B3 is not
authorized.**
