# Original verified data packet in the new Northstar monorepo

The data from `Northstar_Phase1_Phase2_Verified.zip` was already included and reorganized:
`data/raw/`, `data/prepared/`, `data/reports/`, `data_pipeline/`.
See `docs/data_pipeline/PATH_MIGRATION.md` and `original_file_path_mapping.json` for original paths and SHA-256 checksums.

## Source status

- 15 of 16 official sources acquired, 12 statistical prepared datasets and 3 GIS sources.
- 71,501 statistical research rows (14,320 missing values retained), 46 pre-relocation tests.
- The original tax PDF and complete five-county property-tax extraction are unavailable; 4-row Morgan transcription is not publishable.
- Current outputs are research CSVs, not `northstar-prepared-data/v1` import files.
- All real raw/prepared/reports source bytes have been preserved; four incomplete hidden `.zhvi_*` download fragments were excluded.

## Tests

From project root:
```bash
cd data_pipeline
python -m pytest -q
python audit_live_data.py
```

Do not use `run_local.sh` or `--collect` during application boot. Publication and repeated-import safety
require actual Django/PostgreSQL integration tests in later phases.
