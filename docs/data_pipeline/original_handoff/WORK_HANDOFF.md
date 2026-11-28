> Historical input document. Current executed results and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`. Older zero-download and 43-test statements below describe the incoming package.

# Northstar Phase 1–2: Exact ChatGPT Work Handoff

**Handoff date:** November 8, 2026.  **Release status: INTERMEDIATE — no complete live source datasets.**

## What is already finished (do not redo)

1. Researched and configured **16 official source datasets**: Zillow ZHVI/ZORI Metro/City/ZIP (6), FRED mortgage/CPI (2), FHFA state/metro (2), Census 2024 5-year ACS counties/places (2), Utah GIS county/municipal/ZIP polygons (3), and Utah 2025 property tax PDF (1). See `05_documentation/source_access_audit.csv` and the exact URLs in `04_python_pipeline/northstar_data/config.py`.
2. Implemented Python acquisition, serialization checksums, FRED/Zillow/ACS/FHFA adapters, municipal and ZIP geographic filtering, GIS paging, tax PDF extraction scaffold, metric-aware quality reports, command-line incremental retries, original-file provenance ledger, and secure ZIP packaging.
3. **Executed 43 passing tests**, including mocked source APIs and synthetic local end-to-end exports. See `03_quality_reports/test_results.txt` and `03_quality_reports/test_environment.json`.
4. Preserved a separately labeled, four-row manually transcribed real Morgan County property-tax excerpt and its executed quality report. `01_raw_data/browser_transcribed_Morgan_excerpt_2025.txt` is **not a downloaded original PDF**. `02_prepared_data/tax_area_2025_Morgan_BROWSER_EXCERPT_ONLY.csv` is **not full tax coverage**.
5. Re-tested network access: DNS to the official data hosts fails from the current Python environment. This limitation is environmental. All 16 official originals are unavailable locally and no complete-source normalization was performed. Read `03_quality_reports/run_status.json`.

## Credentials

- **Census API key already obtained by user.** In Work's private computer set `CENSUS_API_KEY` as an environment variable before collecting ACS. Do not paste it into source, command history, raw URLs, ZIP, reports, logs or screenshots. This ZIP does not include the key.
- **FRED:** use existing `fredgraph.csv?id=...` public download endpoints, not the credential-requiring FRED API. No FRED key needed.
- Zillow Research, FHFA, Utah GIS and tax PDF official public download endpoints are configured without keys; confirm the source currently responds with actual CSV/JSON/PDF rather than HTTP error, HTML or a changed file layout.

## Root-relative paths

| Path | Meaning |
|---|---|
| `04_python_pipeline/northstar_data/config.py` | 16 source URLs and approved county FIPS |
| `04_python_pipeline/northstar_data/acquire.py` | downloads and raw-original checksums |
| `04_python_pipeline/northstar_data/normalize.py` | source-specific transformations |
| `04_python_pipeline/northstar_data/geography.py` | official polygon filtering and candidate allowlists |
| `04_python_pipeline/northstar_data/quality.py` | executable gate reports |
| `04_python_pipeline/northstar_data/tax_rates.py` | conservative source-specific PDF parsing |
| `04_python_pipeline/northstar_data/cli.py` | end-to-end collection + normalization |
| `04_python_pipeline/tests/` | 43 locally executed tests; keep and extend |
| `04_python_pipeline/create_archive.py` | manifest, SHA, CRC and ZIP packaging |
| `03_quality_reports/source_provenance.json` | original retrieval metadata; **currently empty** |
| `03_quality_reports/run_status.json` | actual outcomes, currently all official sources blocked |
| `05_documentation/source_access_audit.csv` | official URLs/access rules/source limitations |
| `05_documentation/data_dictionary.md` | units, survey vintages, boundaries and identifiers |
| `06_work_handoff/ASTRA_EXECUTION_CHECKLIST.md` | prioritized remaining work and acceptance criteria |

## Commands to run first in Work's network-enabled computer

Unzip into a workspace, `cd Northstar_Market_Data/04_python_pipeline`, then run:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
# Configure CENSUS_API_KEY privately in environment (no source change).
python -m northstar_data.cli --root .. --collect
```

Read `../03_quality_reports/run_status.json` after the run. Retry a failed source without downloading everything again:

```bash
python -m northstar_data.cli --root .. --collect --only fhfa_metro
```

Force a new version when a publisher releases an update:

```bash
python -m northstar_data.cli --root .. --collect --refresh --only zhvi_metro
```

Do not change source adapters simply to make tests pass. Inspect the **actual** file header, publisher documentation, source geometry, date columns and index definitions; only then adapt conservative parsing.

## Critical acceptance gates

- **Geography:** All Weber/Davis/Salt Lake/Morgan Counties; **partial** Utah County through Provo's southern boundary. Do not add all Utah County; do not add Cache County merely because Logan's metro is a research series. Create/review official municipal and ZIP candidate maps. Document cross-boundary city and ZIP uncertainty. All 4 existing Zillow research metros retained, but no metro value represented as city-level.
- **Originals:** All acquired official raw files with verified SHA-256, actual retrieval UTC, exact URL and size. Keep original source bytes; never invent rows.
- **Time series:** Preserve Zillow metric types/RegionIDs/size categories, monthly date coverage, missing values and outliers; FRED weekly mortgage rate **in percent** and CPI-U monthly index; FHFA **index not dollars**, quarterly definitions and base/index methodology.
- **ACS:** All 29 Utah counties and complete state places response, preserve 2020–2024 five-year vintage, survey MOEs and suppression. Mark full Utah County aggregate outside the approved partial-county customer geography.
- **Tax:** Validate full 2025 tax PDF extraction directly against pages/tax-area totals in all in-scope counties. Rows with syntactically valid rates do **not** prove extraction completeness. Property-specific tax application is blocked without a tax-area crosswalk.
- **Quality:** No duplicate series/period keys, invalid values or dates, non-finite values or silently transformed percentages. Missing observations remain missing, atypical changes flagged not removed. Reconcile all live source shapes and dates.
- **Archive:** Execute tests, re-read normalized files, verify source/provenance hash consistency, scan for credentials, build ZIP using `create_archive.py`, verify member SHA-256 and CRC.

## Finalize

```bash
python -m pytest -q
python verify_package.py --root ..
python create_archive.py --root .. --output ../../Northstar_Market_Data_Final.zip
```

Before declaring production-ready, compare `run_status.json`, all `*_quality.json` outputs and the actual saved originals; a successful ZIP build alone does not prove full source readiness. Hand off final archive plus an actual source-by-source completion table and unresolved limitations.

## What must NOT be implemented in this phase

No Django models, PostgreSQL ingestion, React, financial simulation, mortgage calculators, or forecast training. Do not re-architect Northstar or expand beyond agreed geography. Optimize only for accurate, reproducible Phase 1–2 source datasets and reports.
