# Northstar — coding agent working rules

Keep the application layout and never create another nested `Northstar/` folder. The owner's 2026-11-14 request explicitly authorizes the data consolidation described below; older D2-only layout restrictions are historical for that work.

Read these before implementing anything:
1. `README.md`
2. `docs/implementation/START_HERE.md`
3. `docs/implementation/prompts/01_ROOT_FOUNDATION.md`
4. `docs/architecture/market_data/README.md`
5. `data_pipeline/README.md`
6. `contracts/v1/README.md`

**Current authorized phase:** offline repository data consolidation and final PostgreSQL file preparation (owner request 2026-11-14). Use `docs/architecture/postgre/` as the canonical target, preserve its ERDs, retain unique originals and historical releases, and reuse completed preparation. Originals belong under `data/raw/<actual-origin>/`; table-shaped exports under `data/sql_ready/v1/`; historical workspace evidence under `data/archive/`. The relocation ledger resolves sealed historical paths without rewriting historical manifests.
Do not add Django models/migrations, import into PostgreSQL, publish releases or modify active database records. Keep the existing `market_import_drop/` compatibility bundle unchanged. No general acquisition, source refresh or broad UI/backend refactor is authorized.
Do not implement the full UI, customer/simulation engine, market-data REST APIs or additional collectors until separately authorized. B3 is not authorized.

The full verified source data exists under `data/raw/`, `data/prepared/`, and `data/reports/`. Pipeline code is in
`data_pipeline/northstar_data/` with tests in `data_pipeline/tests/`. All successfully acquired original source bytes
were preserved during relocation. Do **not** re-download sources or repeat completed preparation for F0.
The old research manifest at `docs/data_pipeline/original_research_manifest.json` is NOT an importer v1 manifest.
The complete official 2025 tax source was acquired and verified in D1; property-specific tax relationships and assessment-year alignment remain blocked. The old Morgan excerpt is partial. Geographical display approval
must be distinct from parcel/address eligibility.

Treat `docs/architecture/market_data/` as approved design baseline and `contracts/v1/` as import-contract baseline.
Do not commit raw or prepared data and do not copy it into Docker images. Do not store secrets in repository files.
Report actual tests with PASS/FAIL/NOT RUN; never claim Docker/database integration passed without execution.
