> Historical input document. Current executed results and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`. Older zero-download and 43-test statements below describe the incoming package.

# Evidence checklist — final Phase 1–2 release

- [ ] All 16 original source IDs have explicit statuses in `03_quality_reports/run_status.json`; `blocked` != `prepared`.
- [ ] Each raw original is an actual official CSV/JSON/GeoJSON/PDF with publisher URL, confirmed retrieval UTC, byte length and SHA-256, not only a browsed HTML page.
- [ ] `source_provenance.json` entries match current raw file hashes (or manually supplied originals are marked retrieval-unknown).
- [ ] Zillow Metro/City/ZIP source granularity, housing category, seasonal smoothing and native region IDs are preserved.
- [ ] Official polygons and actual map reviewed; four full counties + partial Utah County south to Provo, Logan metro research only, no automatic full-County city/ZIP scope leak.
- [ ] FRED units: mortgage **percent** and CPI-U **index**, with original weekly/monthly frequency and documented missing values.
- [ ] FHFA quarter/year schema and index methodology confirmed from official file, not treated as dollar home values.
- [ ] ACS all 29 Utah counties received, place data geographically reviewed, survey vintage 2020–2024 and 90% MOEs retained.
- [ ] Tax year 2025 and certified/proposed/final adopted rates separated; full PDF extraction compared with printed source pages and all applicable tax areas; no property-to-tax-area guesses.
- [ ] Actual normalized files exist and are independently re-readable with numeric/date/duplicate/non-finite/gap/outlier quality reports.
- [ ] The pipeline does not fill missing values with zero or discard valid outliers automatically.
- [ ] Hard quality errors cause no prepared export; source original remains retained.
- [ ] Real-data coverage and quality counts are based only on downloaded originals, not synthetic tests or the 4-row partial excerpt.
- [ ] All tests executed, no known unhandled exceptions, source licensing and attribution reviewed.
- [ ] No Census key or other credential in code, artifacts, logs or final ZIP.
- [ ] `verify_package.py` and `create_archive.py` pass; final ZIP CRC and manifest SHA-256 member verification pass.
- [ ] Final report explicitly documents any live source not collected, incomplete coverage, or manual validation outstanding.
