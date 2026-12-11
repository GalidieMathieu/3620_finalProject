# Northstar — Implementation entry point

**Current scope (2026-11-29):** [root instructions](../../AGENTS.md) supersede
the historical phase restrictions below. Simulation backend/integration work is
authorized; the engineering-framework assignment additionally permits Codex tooling,
quality gates and a limited shared UI foundation. Use [engineering workflows](../ai/README.md)
and [Simulation interfaces](../architecture/simulation/README.md). Earlier prompts
remain historical records and do not require repeating completed preparation.

**2026-11-14 owner-authorized update:** offline data consolidation and the
PostgreSQL table-file handoff supersede the old D2-only storage restrictions below.
Use `../../data/README.md`, `../data/POSTGRESQL_HANDOFF.md` and
`CURRENT_FEATURE_SCOPE.md`. The existing PostgreSQL ERDs remain canonical.
No models/migrations/database imports/publication or general acquisition are
authorized by this cleanup. The historical B2 compatibility drop is unchanged.

**The project layout is already organized. Do not reorganize or create another nested root.**

## Order of operations

1. **F0:** Finish and test the root, Django, Vite, PostgreSQL, pgAdmin and Docker foundation. Start Codex with `prompts/01_ROOT_FOUNDATION.md`.
2. **B1:** Implement 13 Market-data models/migrations (`prompts/02_MARKET_DATABASE.md`).
3. **Offline export bridge:** If not already provided, derive new `northstar-prepared-data/v1` manifest and
   19-column `market-observations/v1` exports **from local research CSVs** (`prompts/02A_OFFLINE_EXPORT_BRIDGE.md`).
   Preserve original research files/missingness, resolve display-vs-parcel flags, rental history windows.
4. **B2:** Import only valid contract data with atomic published releases and idempotency tests (`prompts/03_PREPARED_IMPORTER.md`).
5. **B3:** Implement Market-data read APIs (`prompts/04_MARKET_READ_API.md`).
6. **Later:** Customer domain, Simulation domain and full frontend.

## Data and contracts

- Existing source code: `data_pipeline/`; originals: `data/raw/`; research CSVs: `data/prepared/`; QA: `data/reports/`.
- Original research manifest: `docs/data_pipeline/original_research_manifest.json` (NOT the import contract).
- Original path/file hashes: `docs/data_pipeline/original_file_path_mapping.json`.
- Approved import schema: `contracts/v1/`.
- D1 acquired the complete official 2025 tax PDF. The old Morgan excerpt remains partial; parcel/tax-area and assessment-year relationships still need review.
- Geography: Weber, Davis, Salt Lake and Morgan counties, plus northern Utah County through Provo;
  Logan metro research-only, and display eligibility distinct from address/parcel eligibility.

## Operating boundary

F0, B1, offline B1.5 and B2 are implemented. D1 acquired and independently verified additional sources. Current D2 authorization covers only offline file promotion/preparation, with no database imports, publication or backend changes. Stop before the independent readiness audit.
B3 requires a separate request. Importer commands, startup behavior and actual
PostgreSQL integration results are recorded in `B2_VALIDATION.md` and
`../../backend/apps/market_data/IMPORTER.md`.

F0 and B1 can proceed without further data preparation. Avoid new downloads and unnecessary changes
to existing source code. Do not certify end-to-end Docker or PostgreSQL imports until actually executed.
