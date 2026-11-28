# 06 — Implementation roadmap (revised)

**Rule:** One bounded Codex task per phase, with tests and a stop gate. The real repository was not supplied; first inspect current paths, dependency management, Compose topology and migrations. Never let a change in Market-data break existing Customer or Simulation code.

| Phase | Work | Can begin before data ZIP? | Acceptance gate |
|---|---|---|---|
| **0 — Repo audit** | Inspect Django/React/Docker/project conventions; review 13-entity schema/contract; identify conflicts | Yes | Exact, evidence-based audit; no code changed |
| **1 — Docker foundation** | Adapt Compose, backend/frontend images, DB named volume, one-shot migrations, startup scripts; configure import/artifact mounts; leave sync disabled/not implemented until later phase | Yes | Django/React start + restart with no import data; PostgreSQL survives `down/up`; no user-data loss |
| **2 — Database schema** | Implement 13 Market-data entities, migrations, constraints, indexes and DB tests | Yes | PostgreSQL migrations/constraint tests pass, existing apps intact |
| **3 — Contract and artifact verification** | Manifest schema, path containment, hashes, typed prepared CSV/Parquet reader, contract tests using tiny test fixtures | Yes, test fixture only | Reject tampered/malformed artifacts; handle `NO_INPUT`; no network calls |
| **4 — Staging, idempotency, publication** | Resolve series/geography, bulk observations, immutable release artifacts, diff and atomic pointer; concurrency safety | Yes, test fixture only | Rerun unchanged=NOOP; bad candidate cannot displace prior version |
| **5 — Startup synchronization** | Implement `market_sync_prepared`, enable Compose one-off `market-sync`, logs/status and start scripts; accept actual external ZIP when available | Mostly; actual data verification waits | Supported start runs import once; no data/network needed to boot; failed import does not stop web |
| **6 — Query interface** | Publish-only typed MarketDataQueryService; Simulation dependency integration without financial engine redesign | Yes, with fixtures | API/service reads correct published series and provenance, never raw CSV |
| **7 — Real-data integration and acceptance** | Receive GPT-6/Work ZIP, verify contract, use all approved datasets, run revision, restart and stress tests; document live quality issues | **No** | Reproducible end-to-end test with real prepared ZIP and no fabricated data |

## Phase 0 detailed acceptance

- Identify actual Django project root, Python/Django versions, installed apps, migrations, settings and requirements.
- Identify actual frontend path/package manager; verify existing Dockerfiles/Compose to avoid duplicate services.
- Confirm PostgreSQL state and conflict-free schema naming.
- Review the source-preparation ZIP's actual file layouts when available; otherwise use section 12 as an agreed contract and flag deviations for reconciliation.
- Record proposed file placement and test commands. **Stop without implementation.**

## Phase 1 detailed acceptance

- Named `postgres_data` volume; optional `market_artifacts` named volume (no reliance on ephemeral container writes).
- Compose `db` healthcheck; `migrate` one-shot completes successfully before API begins; frontend linked to API appropriately.
- `api` start succeeds even when import directory is empty. Set up read-only mount and no code that requires an import on startup.
- `scripts/start.sh` and `scripts/start.ps1` exist and are suited to repo; until Phase 5, either omit sync or print an explicit 'sync not implemented yet' message rather than fail misleadingly.
- `docker compose down` then `up` preserves real database state. Document warning that `down -v` removes named volumes.
- No external data download and no migration performed inside every API worker process.

## Phase 2 detailed acceptance

- 13 model entities per section 02 (12 original entities adjusted + ReleaseArtifact join).
- Verified uniqueness, `PROTECT` behavior, valid Decimal/date, initial publication race locking plan, app migration compatibility.
- No source-specific parser needed; prior Customer/Simulation models remain unchanged.

## Phase 3 detailed acceptance

- JSON schema validation for exact contract version; source/metric/geo ID policies verified.
- All declared relative paths resolve under mount; path traversal/symlink/tamper rejected; hash count and bytes validated.
- Prepared CSV/Parquet reader preserves numeric precision, dates, period bounds and missing/invalid distinctions.
- No live HTTP/API/ZIP download required by normal tests.

## Phase 4 detailed acceptance

- Persistent immutable artifacts and release/observation history, with full release scopes.
- No-op on unchanged fingerprint; revised values result in new release and audit.
- Invalid candidate never changes active pointer. Concurrent imports/publish attempts serialize safely; transaction-safe first publish.

## Phase 5 detailed acceptance

- `start` scripts always invoke `market-sync` following successful startup/migration, including when containers are already running.
- `market-sync` iterates **all validated manifest entries**, reports per-dataset status (published/noop/rejected/failed/missing).
- Empty/missing manifest prints `NO_INPUT`; website still starts. Bad data prints error and retains previously published data.
- `docker compose run --rm market-sync` refreshes without app restart.
- Documentation and warning/readiness UX show when market data are unavailable or stale.

## Phase 6 detailed acceptance

- MarketDataQueryService returns explicit source/metric/units/frequency/adjustment/geo/version/coverage.
- No implicit local fallback, no unpublished observations; exact dates ordered and bounded.
- Missing series returns typed error/readiness status rather than zero.

## Phase 7 detailed acceptance

- Actual external ZIP imported without modifying its raw data or adding a second source ETL pipeline.
- Every available required dataset has passed importer checks (or is explicitly blocked and reported).
- On two consecutive supported starts, duplicate rows/releases do not accumulate; active series remains consistent.
- Revised bundle produces a new release with revision diff; failed bundle retains previous release and web remains operational.
- A backup/restore drill covers `postgres_data` and persistent artifacts, not only DB rows.

## Work that remains outside this project

Source access audit, API keys, downloads, allowed scraping, source parsing, local geography crosswalk creation, original raw-data checks and preparation reports are owned by the external GPT-6/Work pipeline. Django does not recreate this. Forecast model training, the full financial simulator, customer onboarding and UI redesign are not part of phases 0-7.
