> Historical input document. Current executed results and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`. Older zero-download and 43-test statements below describe the incoming package.

# Executed quality results — November 8, 2026

## Real partial excerpt: only 4 tax-area rows

The separately labeled manual excerpt from Utah's 2025 Morgan County tax-area report contains:

| Tax area | Auditor-certified | Proposed | Final adopted |
|---|---:|---:|---:|
| 007 - 0000 | 0.008310 | 0.008298 | 0.008298 |
| 008 - 0000 | 0.009472 | 0.009472 | 0.009472 |
| 009 - 0000 | 0.014757 | 0.014745 | 0.014745 |
| 010 - 0000 | 0.012757 | 0.012745 | 0.012745 |

Executed checks on these 4 records: **4 rows, 4 distinct tax-area keys, 0 missing values, 0 duplicate county/year/area combinations, 0 final rates outside [0, 0.2]**. The source is a **partial manual transcription**, not the original downloaded 505-page PDF; the findings **do not generalize to all Utah tax areas**. See `03_quality_reports/tax_area_2025_browser_excerpt_quality.json`.

## Python test results

**43 automated tests pass**: source schemas, negative paths, mocked Census and ArcGIS requests, incomplete-file refusals, geographic eligibility, failing quality gates, end-to-end local-data import/export, date-frequency handling, source semantics and separation of ZIP, city, metro and county identity. Tests use **synthetic fixtures** and the four-record existing excerpt; they do **not** establish successful live download/processing. Read `03_quality_reports/test_results.txt` and `03_quality_reports/test_environment.json`.

## Live execution results

- **0/16 official full-source original datasets** downloaded into this Python runtime.
- **0** complete Zillow/FRED/FHFA/ACS/UGRC/tax outputs prepared on real source files.
- The per-host DNS checks in `03_quality_reports/run_status.json` failed. A separate attempt to transfer FHFA's official CSV through the available downloader also failed. No local environment has been able to supply original bytes.
- Consequently, historical missing-data totals, source row/column dimensions, observed geography counts, downloaded-file checksums and current release vintage cannot be claimed.

## Unverified checks mandatory before use

1. Original full datasets must be downloaded and their SHA-256s and retrieval timestamps recorded.
2. Live Zillow source headers, month columns and geographic selection counts must be audited.
3. Live Census statewide 2024 ACS estimates and 90% MOEs must be checked, with geographic place ambiguity disclosed.
4. Official Utah county/municipal/ZIP polygon coverage and the Provo cutoff must be visually inspected. ZIP boundary overlaps need explicit eligibility review.
5. FHFA official quarterly layouts/series naming and index methodology must be confirmed.
6. Full official tax PDF extraction must be reconciled to printed source tables by county and tax area, followed by property-to-tax-area matching before financial use.
7. All output files must pass source-specific quality checks and readback, ZIP CRC, SHA-256 verification and credential scans.

**No fabricated observations, inferred tax rates, or imputation are permitted to satisfy these checks.**
