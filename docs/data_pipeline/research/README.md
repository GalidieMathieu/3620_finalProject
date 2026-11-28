> Historical input document. Current executed results and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`. Older zero-download and 43-test statements below describe the incoming package.

# Northstar — Market Data Collection & Preparation

**Intermediate engineering package, audited November 8, 2026**

This covers **Phase 1: official data collection** and **Phase 2: Python source normalization, geographic restriction, and quality reports**. It does **not** implement Django/DRF, PostgreSQL ingestion, React, financial simulation, or forecasting.

## Actual state

- **16 official dataset endpoints configured** (6 Zillow, 2 FRED, 2 FHFA, 2 ACS, 3 UGRC GIS, 1 Utah tax PDF).
- **0 complete original source datasets downloaded in this execution environment.** DNS resolution blocks official data hosts here. The official publisher URLs were researched and the failure is environmental, not proof that the publishers are inaccessible elsewhere.
- **0 complete official source datasets normalized locally.** No historical data quality numbers have been invented.
- **43 automated tests passed**, including synthetic end-to-end, negative/failure, source identity, API-schema, quality gate, and geographic-boundary tests. This is *test-fixture validation*, not a live source run.
- **4 manually transcribed Morgan County tax-area observations** remain in a separately labeled partial sample. These are not an original PDF and must never be represented as a complete tax archive.

Read `06_work_handoff/ASTRA_EXECUTION_CHECKLIST.md` and `06_work_handoff/WORK_HANDOFF.md` before running ChatGPT Work.

## Layout

| Path | Purpose |
| --- | --- |
| `01_raw_data/` | Source originals when available; currently only explicitly labeled partial transcription |
| `02_prepared_data/` | Normalized data; currently four-record tax excerpt only |
| `03_quality_reports/` | Executed quality checks, network diagnostics, raw provenance, test evidence |
| `04_python_pipeline/` | Python source collectors, normalizers, validators, geographic filters, CLI, tests, ZIP packager |
| `05_documentation/` | Source catalog, metric definitions, limits, geographic contract, quality criteria |
| `06_work_handoff/` | Exact Astra continuation commands, blockers, verification checklist |
| `manifest.json` | SHA-256 digest for every packaged file and dynamic completion counts |

## Run in a network-enabled Linux/macOS shell

From `04_python_pipeline/`:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
# Set CENSUS_API_KEY securely in the process environment. Do not include it in a script or archive.
python -m northstar_data.cli --root .. --collect
# Retry only individual sources without re-downloading completed originals:
python -m northstar_data.cli --root .. --collect --only fred_mortgage30us
# Use --refresh to replace an existing original with a fresh official download:
python -m northstar_data.cli --root .. --collect --refresh --only fred_mortgage30us
python verify_package.py --root ..
python create_archive.py --root .. --output ../../Northstar_Market_Data_Final.zip
```

The collector will not fill missing observations, silently substitute different metrics, convert FRED percentage values to fractions, or export datasets that fail hard quality checks. For repeatable downloads, `03_quality_reports/source_provenance.json` records successful retrieval metadata and original checksums; if a local file changes without provenance, retrieval time is marked unknown rather than fabricated.

The **Census key was supplied by the user**, but is deliberately **not present here**. It must be supplied as `CENSUS_API_KEY` through ChatGPT Work's private execution environment. **FRED public graph CSV endpoints do not need a FRED API key.** No web scraping of Zillow listing pages is necessary or authorized by this package.

## Interpretation and safe usage

The pipeline keeps Zillow modeled home values and rents, FHFA price indexes, Freddie Mac rates, CPI, ACS estimates, property-tax-area rates, and GIS shapes as distinct source-defined measurements. A metro value is **not** a municipal or property value, a ZIP polygon is **not** a Census ZCTA, and an entire Utah County ACS estimate is **not** representative of Northstar's partial Utah County corridor.

Before public release, verify source attribution and redistribution terms, especially Zillow Research's publishing terms: https://www.zillow.com/research/data/ and https://www.zillowgroup.com/developers/api/public-data/real-estate-metrics/ . Do not publish raw research datasets or customer-facing charts without the required license review and attribution.

The official source URLs and their limitations are documented in `source_access_audit.csv`. **A successful test suite is not sufficient for release**: all full original downloads, per-source reports, output geography and semantics, and tax completeness must be independently verified with real data.
