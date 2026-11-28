> Historical input document. Current executed results and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`. Older zero-download and 43-test statements below describe the incoming package.

# Remaining tasks (only those not performed locally)

**Blocker:** This Python execution environment cannot resolve official source hosts and the separate download path cannot retrieve the FHFA CSV. The full original datasets must be downloaded and verified in ChatGPT Work's internet-enabled environment.

1. Configure the existing Census key privately. No key is needed for FRED's public graph CSV endpoint.
2. Collect three official UGRC geographic layers first and validate the partial Provo/Utah County customer corridor; review ZIP candidates and cross-boundary names.
3. Collect six Zillow time-series, two FRED series, two FHFA HPI sources and both ACS 2024 profile responses.
4. Download the full official Utah 2025 tax-area PDF and verify the parser against printed pages/counties. Do not extrapolate from the four-row Morgan excerpt.
5. Extend tests to exact live schemas when necessary, then report real (not fixture) counts, nulls, temporal coverage, geography, release vintage and outliers.
6. Validate original and prepared SHA-256, source retrieval times, output readability, source licenses, package integrity and no exposed credentials.
7. Create final archive with `04_python_pipeline/create_archive.py` and report remaining genuine gaps.

Use `06_work_handoff/ASTRA_EXECUTION_CHECKLIST.md` for detailed acceptance evidence and `WORK_HANDOFF.md` for commands. No other app/backend/forecast implementation is in scope.
