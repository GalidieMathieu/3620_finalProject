> Historical input document. Current executed results and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`. Older zero-download and 43-test statements below describe the incoming package.

# Astra Work — Prioritized Action Checklist

This is a completion queue, **not** an architecture project. Preserve existing code and verified results; correct adapters only when publisher downloads demonstrate an actual mismatch.

## P0 — Establish runtime and acquire official data

- [ ] Unzip and install `04_python_pipeline/requirements.txt` in an isolated virtual environment; execute all tests.
- [ ] Inject the already obtained Census key through the private process environment. Do not include the key in any persistent deliverable. FRED public CSV needs none.
- [ ] Run `python -m northstar_data.cli --root .. --collect`. Inspect per-source statuses in `03_quality_reports/run_status.json`; do **not** assume all sources succeed.
- [ ] Retry individual failed sources with `--only SOURCE_ID`; use `--refresh` only when intentionally fetching newer originals. All original raw downloads must preserve UTC timestamps and SHA-256 in `source_provenance.json`.
- [ ] Verify the exact publishers' headers, content types, released definitions, update timestamps and usage restrictions. Reject authentication HTML/JSON errors presented as CSVs.

## P1 — Build reliable geographic allowlists (blocking city/ZIP housing data)

- [ ] Download official Utah county, municipal and approximate ZIP polygons through configured UGRC endpoints.
- [ ] Check FIPS IDs and count official features. Generate `approved_municipalities.csv`, `approved_zip_candidates.csv`, and `customer_coverage.geojson`.
- [ ] Validate all of Weber, Davis, Salt Lake and Morgan counties; restrict Utah County by the documented approximate Provo southern limit and review official municipality boundaries.
- [ ] Visually inspect boundary cities: Provo, Springville, Lehi, American Fork, Pleasant Grove, Lindon, Orem, Eagle Mountain and Saratoga Springs. Distinguish partially overlapping ZIPs from wholly contained ones.
- [ ] Do not equate Census places, Zillow RegionIDs, ZIP polygons and ZCTAs automatically. Customer eligibility on an overlap must be reviewed.

## P2 — Housing / macro / survey normalization

- [ ] Run 6 Zillow datasets and quality-check all in-scope region-month observations. Keep Salt Lake City, Ogden, Provo and Logan metro histories, with Logan only for research.
- [ ] Run mortgage and CPI FRED public CSVs; confirm actual series/date headers and preserved percent/index units and weekly/monthly frequencies.
- [ ] Run FHFA quarterly state and metro CSVs; verify actual FHFA index methodology, naming, identifier, seasonality and quarter/year fields.
- [ ] Run 2020–2024 ACS 5-year counties/places; confirm state scope and record 90% margins of error, missingness and vintage.
- [ ] Review the official tax-area PDF with page sampling (not merely successful regex matches), preserve certified/proposed/adopted rates separately and report all counties/areas extracted. Investigate property tax area crosswalk; do not infer a tax area from city alone.

## P3 — Prove quality and package

- [ ] Run automated tests **and** independently validate live downloaded rows and normalized outputs (counts, dates, gaps, missingness, duplicates, nonnumeric entries, positive-value checks, outlier flags, geographic boundaries).
- [ ] Preserve original raw files and byte hashes. Original download timestamp must be real; if manually placed, record source retrieval time as unknown.
- [ ] Ensure no synthetic test fixtures appear in `01_raw_data` or `02_prepared_data` as real datasets. Keep the Morgan excerpt clearly labeled partial.
- [ ] Confirm Zillow terms/attribution and publication/redistribution restrictions before publishing raw data or customer reports.
- [ ] Execute `python verify_package.py --root ..` and `python create_archive.py --root .. --output ../../Northstar_Market_Data_Final.zip` from `04_python_pipeline`.
- [ ] Deliver the ZIP, source-by-source true completion status, real-data quality findings, and any unresolved source/geography/semantics issues.

**Do not finish until the complete original sources actually exist or each missing source is explicitly marked blocked.** Complete data correctness is more important than a superficially complete archive.
