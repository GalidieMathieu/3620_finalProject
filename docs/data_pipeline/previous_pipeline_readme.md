# Verified Phase 1–2 market-data pipeline — already included

This folder contains the *entire extracted contents* of the user-provided `Northstar_Phase1_Phase2_Verified.zip`, preserved without changing member bytes. No additional dataset download is required to begin development.

- Original ZIP SHA-256: `361a0a0e5a87cbfbec039d3de6bd629e0d588995adeccca992f16eb100fef6ce`
- Original ZIP members: 136
- Source root: `data_pipeline/Northstar_Market_Data/`
- Python implementation: `data_pipeline/Northstar_Market_Data/04_python_pipeline/`
- Original collected source bytes: `01_raw_data/`
- Existing research outputs (not importer-ready): `02_prepared_data/`
- QA, coverage and source evidence: `03_quality_reports/`
- Current source status: `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`

## Scope and data state

The source packet reports 15/16 official sources acquired, 12 statistical data products, 3 GIS sources, 71,501 prepared statistical rows, and 46 tests. The tax PDF remains unavailable; the 4-row Morgan excerpt is **not** a complete tax dataset. The original geographic boundary is a reviewed approximation; 13 municipal candidates and 52 boundary-crossing ZIP candidates require eligibility caveats. Do not silently exclude Salt Lake City, Lehi or Draper from *display* due to seam flags. No parcel-level eligibility is confirmed by these geometry filters.

The research outputs contain missing observations intentionally, and the original `manifest.json` is a research integrity manifest. They cannot yet be imported under `northstar-prepared-data/v1`.

## Safe offline checks

From `data_pipeline/Northstar_Market_Data/04_python_pipeline/`:

```bash
python -m pytest -q
```

Use the existing code as the source of truth for any offline export adapter. **Do not run `run_local.sh` just to inspect the dataset:** it calls the collector and may contact live sources. Never silently re-download raw data or redo already verified preparation. Do not run any data collection during Docker startup.

## Source and security precautions

These bundled source bytes are for local noncommercial development and provenance. Review per-source redistribution and attribution before publishing any raw data to a public repo or public web app. Preserve the original source archive fingerprint in `ORIGINAL_ARCHIVE_PROVENANCE.json` and source-specific hashes in its own manifests. The original ZIP contained 4 hidden partial download files; preserve their existence as historical evidence but do not treat them as authoritative input datasets.

The accompanying root `.gitignore` excludes raw, prepared and report data. Keep the Python source and tests under version control only after a deliberate commit review.
