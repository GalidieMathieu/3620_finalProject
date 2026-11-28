# 09 — Codex handoff: start while the dataset ZIP is being prepared

**Attach this full ZIP, not a single README, to Codex.** Ask Codex to read root and numbered README files and inspect the actual repo before implementing. These documents specify requirements, not proof of existing code.

## Prompt A — Phase 0, repository audit (no code)

> Act as a senior Django/PostgreSQL engineer. Read every README in the attached `Northstar_Market_Data_Architecture_Revised` archive, especially sections 01, 02, 11 and 12. Inspect the **actual** Django/React repository: project roots, dependencies, Docker files, Compose services, DB settings, existing models/migrations, tests and source folders. Identify conflicting paths, versions or existing ETL code. Another ChatGPT workflow is collecting, validating and preparing market data into a manifest-based ZIP; **do not recreate its downloader or Zillow parser**. Produce an evidence-based compatibility audit, exact adaptation plan and Phase 1 file list. Change no code; stop.

## Prompt B — Phase 1, Docker foundation

> Use the Phase 0 audit and attached revised architecture. Implement **Docker Phase 1 only**: adapt existing Compose rather than replacing it unnecessarily, configure persistent PostgreSQL and private market-artifact volumes, backend/frontend images, DB healthcheck, one-shot migrations and documented start scripts for Bash and PowerShell. The site must start with no market-data ZIP and no external network. Include read-only import-drop mount; do not implement market-sync code yet—leave a clear phase gate. Use `integration_templates/` only as an example; honor the verified repo paths/toolchain. Run Compose config/build/start/smoke checks if the environment permits. Do not touch Customer/Simulation models or implement ETL; stop.

## Prompt C — Phase 2, revised schema and migrations

> Implement **Phase 2 only** using section 02: 13 market-data models including `DataArtifact` and `ReleaseArtifact` instead of old `RawArtifact` single-file FK. Preserve existing Django/Customer/Simulation models, apply Django migrations in PostgreSQL and write integrity/uniqueness tests. Do not import data, scrape, implement financial logic or modify the external Python preparation pipeline; stop after evidence-backed test report.

## Prompt D — Phase 3, import contract and artifact validation

> Implement **Phase 3 only** from section 12: exact `northstar-prepared-data/v1` manifest reader, strict prepared observations CSV reader, SHA-256, safe relative paths/symlink rejection, geographic/units/dates/quality checks, and fixture-based tests. No external HTTP requests or new Zillow raw parser. Do not publish or modify a production dataset; stop.

## Prompt E — Phase 4, stage/publish and idempotency

> Implement **Phase 4 only**: create source/series/release references from validated prepared records; register content-addressed artifacts; create immutable `DatasetRelease` and observations; compare releases, enforce full-snapshot and quality rules; atomically publish with dataset-row lock and PublicationEvent; add test for NOOP, revised source, invalid candidate, concurrent imports, rollback safety. No source-specific downloading; stop.

## Prompt F — Phase 5, startup market sync

> Implement **Phase 5 only**: `market_sync_prepared` discovers all eligible manifest dataset entries and handles missing manifest/unchanged/new/failed statuses. Wire it into the one-off `market-sync` Compose service and the supported `start.sh`/`start.ps1` scripts. **API must not wait for successful market sync**; invalid/missing prepared data must not take down Django or replace old publication. Provide manual `docker compose run --rm market-sync` refresh path, status output and tests. No provider scraping or raw Zillow parser; stop.

## Prompt G — Phase 6, market-data query contract

> Implement **Phase 6 only**: typed MarketDataQueryService to retrieve exact published metric/geo/methodology observations with provenance, dates, Decimal units and dataset freshness. No unpublished data, no exact-ZIP claim from metro data, and no direct original-source file reading. Use existing Simulation code only through an approved interface, no complete simulator rewrite; stop.

## Prompt H — Phase 7, real-data integration after GPT-6/Work ZIP arrives

> Read the actual prepared-data ZIP's `manifest.json`, data dictionary, quality reports, handoff and tests. Reconcile with section 12 **without losing meaning or changing units**. Run the real importer end-to-end for all valid approved dataset entries; preserve blocked ones with explicit status. Test clean start, repeat start, new release, invalid release, on-demand sync, restart persistence and backups. Provide evidence and report exact real row counts, acceptance failures and fixes. Do not claim source data was verified unless you actually checked its files.

## Completion report expected for every phase

- Verified repo paths/versions and exact files modified.
- Database/Compose changes, migration names and config status.
- Commands run, tests passed/failed/skipped with reasons.
- Contract inputs/outputs and assumptions.
- Acceptance gates passed or blocked and concrete evidence.
- Any discrepancies/ADRs; state explicitly whether next phase can begin.

## What Codex must not do

- Duplicate source collectors or data-preparation scripts already being built by GPT-6/Work.
- Add ClickHouse, Kafka, Redis, Celery or new microservices without requirement.
- Pull external source data when a user requests a simulation.
- Commit secrets or place raw ZIPs in frontend public files.
- Pretend test fixtures are actual downloaded prices.
- Assume the previous 12-model schema overrides this updated 13-model specification.
- Publish an incomplete/invalid bundle or conflate ZIP/city/metro geography.
