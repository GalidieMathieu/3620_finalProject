# Northstar — Backend-first implementation with verified market-data pipeline INCLUDED

**Single-extraction project handoff.** This package contains the complete original verified Phase 1–2 market-data pipeline **as real folders and files**, not merely a source report or a pointer to a separate archive.

The verified pipeline has been extracted byte-for-byte from `Northstar_Phase1_Phase2_Verified.zip` into:

`data/`

This directory includes `01_raw_data/`, `02_prepared_data/`, `03_quality_reports/`, `04_python_pipeline/`, `05_documentation/`, `06_work_handoff/`, `README.md`, and the original research `manifest.json`. The archive's original SHA-256 is retained in `data_pipeline/ORIGINAL_ARCHIVE_PROVENANCE.json`.

**Do not redo collection or preprocessing.** It is 15/16 acquired official sources, 12 prepared statistical datasets, 3 GIS sources, 71,501 statistical rows, and 46 previously reported passing tests. This does **not** certify PostgreSQL import readiness. The existing research CSV/manifest formats must be **non-destructively adapted** to the approved v1 import contract when the backend importer is implemented. Preserve the original research data, QA, raw evidence, and existing provenance. Block incomplete Utah 2025 tax data.

## Read and execute

1. Read `IMPLEMENTATION_START_HERE.md` and `docs/implementation/prompts/01_ROOT_FOUNDATION.md`.
2. Read `data_pipeline/README.md` and inspect the actual data files; **do not redownload them**.
3. Implement F0: project root, Django/DRF, minimal React/Vite scaffold, PostgreSQL, pgAdmin, Docker Compose, health endpoint and persistent volumes. **No Market-data models or import during F0.**
4. Continue with B1 schema, then **offline import export compatibility** (`docs/implementation/prompts/02A_OFFLINE_EXPORT_BRIDGE.md`) only if a corrected v1 export is not already present. Then B2 importer, market API, and later features.
5. Keep raw, prepared, and quality data out of Git and Docker build contexts. They are bundled in this delivery so development can proceed with the actual datasets, not so raw third-party files are automatically committed or redistributed.

### Geographic scope

All Weber, Davis, Salt Lake, Morgan Counties; approved northern Utah County municipalities through Provo. Logan is research-only. The current south latitude clip, boundary-overlap flags and ZIP approximations are **not parcel eligibility**. City-level display eligibility must be distinguished from address/parcel verification.

### What's not finished

- Utah 2025 tax-area PDF and verified 5-county extraction/crosswalk are blocked.
- Research exports do not yet match the `northstar-prepared-data/v1` manifest + 19-column `market-observations/v1` record format.
- Twelve-month YoY depends on t and t-12 (normally 13 contiguous monthly observations for an uninterrupted window).
- No Django or Docker application is implemented yet; Codex must implement and test it. Database idempotence and Docker starts are **not** verified by the data pipeline alone.

Follow `docs/implementation/` and approved `docs/architecture/market_data/` for engineering requirements. Reference Compose/Dockerfiles are templates until Codex builds and tests the application.
