> Historical input document. Current executed results, schema corrections and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`.

# Copy/paste into ChatGPT Work — Astra High

Act as a senior data engineer and geospatial/financial-data scientist. Continue Northstar's Phase 1 (data acquisition) and Phase 2 (Python data preparation) using the attached updated `Northstar_Market_Data` ZIP. This is an **execution** task, not a design-only task.

First read `06_work_handoff/WORK_HANDOFF.md`, `06_work_handoff/ASTRA_EXECUTION_CHECKLIST.md`, `05_documentation/source_access_audit.csv`, and `03_quality_reports/run_status.json`.

The existing Python collectors, normalizers, geographic rules, quality gates, provenance ledger and ZIP packager are implemented, and 43 synthetic/fixture tests passed. There are **no full downloaded originals or prepared official live datasets** in this ZIP because this execution environment could not resolve data providers. Keep completed work; do not duplicate design/research.

Use your network-enabled computer to acquire the 16 official sources. The Census key was already supplied to the user and must be set as `CENSUS_API_KEY` privately (never write or display the value). Obtain FRED's public `fredgraph.csv` downloads without a key. Run the pipeline and tests; inspect exact live source formats, then fix only verified adapter problems. Verify geography (Weber/Davis/Salt Lake/Morgan Counties plus partial Utah County north through Provo, **not all Utah County**), individual source definitions, temporal frequency, percentages vs indexes, full ACS margins of error and the full tax PDF extraction. Retain the four historical research metro series including Logan as research only.

After actual data preparation, write real per-source quality reports and prove each output exists, is readable and is backed by original checked data. Check licensing and attribution. Create `Northstar_Market_Data_Final.zip` with `04_python_pipeline/create_archive.py`. Deliver source-by-source completion status, exact uncompleted work, actual quality findings and the final archive.

Do not implement Django, Postgres integration, React, financial simulations, or forecasting models. Accuracy and reproducibility take priority over superficial completeness.
