# Northstar — START HERE (bundled dataset edition)

Your goal is to create the **whole monorepo foundation first** and then implement the **backend first**. The final React product can follow stable Django APIs. Work in one repository and use a phase gate after each tested milestone.

## Already done and physically included

`data/` is the verified source-research package, unpacked into this project. It includes:
- 15 officially acquired originals out of 16 attempted sources, 3 GIS resources, 12 prepared statistical datasets;
- real Zillow ZHVI/ZORI, FRED, FHFA, Census ACS, Utah GIS data, original responses and provenance;
- 71,501 statistical rows (57,181 nonmissing; 14,320 missing research observations);
- Python source adapters, verification code, tests and quality reports;
- blocked original 2025 tax-area PDF, incomplete Morgan excerpt only;
- an old **research** `manifest.json` that is **not** the approved Django import manifest.

**Do not re-download, re-scrape, re-prepare, or replace these files.** First inspect exact contents and test reports. The old ZIP was expanded *unchanged*. Four hidden partial-download fragments are still present as original historical artifacts; exclude them from active datasets, and clean only in a future documented derivative package. See `data_pipeline/README.md`.

## Priority 0 — Application foundation F0

Use `docs/implementation/prompts/01_ROOT_FOUNDATION.md`. Codex inspects Git/workspace, creates `backend/`, minimal `frontend/`, `docker/`, `scripts/`, `.env.example`, `.gitignore`, `compose.yaml`, `market_import_drop/`, and persistent database artifacts. Django 5.2/DRF + PostgreSQL 16 + pgAdmin + Vite React TS. It must run health checks, minimal API proxy, migrations, Docker checks where possible. **Stop after F0.** This stage does not need to modify or re-run the data pipeline, and must not import the existing non-contract CSVs into PostgreSQL.

## Priority 1 — Market-data schema B1

Use `docs/implementation/prompts/02_MARKET_DATABASE.md`. Implement 13 architecture entities, migrations and database integrity tests. Do not yet ingest real data.

## Priority 1.5 — Non-destructive offline export adapter (only if needed)

Use `docs/implementation/prompts/02A_OFFLINE_EXPORT_BRIDGE.md` only if no corrected `northstar-prepared-data/v1` files are already present. Read from the existing prepared CSVs **offline**; add new 19-column export files and a distinct v1 manifest, retain original source files and missingness in reports. Do not fetch or regenerate original datasets. Correct geographic display-versus-parcel flags and sparse rental-history readiness in derived metadata. Tax remains blocked.

## Priority 2 — Importer B2

Use `docs/implementation/prompts/03_PREPARED_IMPORTER.md`. Accept only valid contract exports; validate SHA, source identity, units and geography. Preserve immutable releases and make repeated imports NOOP. After adapter is complete, run live data integration tests; only then claim import readiness.

## Priority 3+ — Market-data API, Customer, Simulation

Use subsequent Codex prompts in order. Keep provenance, availability, uncertainty and geography labeling attached to every observation used by an endpoint. Full frontend features last.

## Important integration rules

- Both source pipeline and Docker root must coexist in same monorepo; do not create a second nested Northstar root.
- Never package raw third-party data inside Docker images or Git commits.
- Normal Docker start should **not download external sources**. Once importer exists, supported startup wrapper can inspect local incoming v1 bundles and perform nonblocking idempotent sync.
- Missing/corrupt/tax-blocked data must never prevent Django from starting or replace the last valid published release.
- `northstar-prepared-data/v1` contract is binding. Research `manifest.json` is a distinct format.
- Distinguish PASS versus NOT RUN for Docker/PostgreSQL operations.
