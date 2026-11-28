# Source precedence and verified evidence

The full Phase 1–2 data pipeline is INCLUDED directly under `data/`, with original member bytes preserved. The original source ZIP SHA-256 is recorded in `data_pipeline/ORIGINAL_ARCHIVE_PROVENANCE.json`. Earlier docs referring to a separate archive are superseded by this combined handoff.

Trust, in descending order: (1) latest user instructions; (2) `IMPLEMENTATION_START_HERE.md`; (3) the approved numbered `docs/architecture/market_data/` specifications and exact v1 import contract; (4) data bytes and QA/provenance in the bundled pipeline; (5) historical handoff documents; (6) original PDF product context.

The source research data is verified within its documented limits: 15/16 official sources, 12 statistical datasets, 3 GIS sources, 71,501 rows and 46 prior tests. It is **not** import-ready because its research schema/manifest differs from v1. No PostgreSQL/Docker idempotence or runtime was proved by this archive. A missing Utah property-tax original remains blocked; geographic display is distinct from exact address eligibility; 12-month monthly YoY uses t vs t-12.

For Codex: first implement F0, then B1, optional offline v1 export bridge (without redownloading), B2 importer, B3 API, later Customer/Simulation. Document architecture deviations rather than silently changing the contract.
