# Verified data relocation and provenance

The original `Northstar_Phase1_Phase2_Verified.zip` was included in the previous handoff.
All valid raw observations, prepared research exports, quality reports, test fixtures, and official source documentation
have been moved **without changing their file bytes** into the new monorepo layout.

| Original source-packet directory | Current directory |
|---|---|
| `01_raw_data/` | `data/raw/` |
| `02_prepared_data/` | `data/prepared/` |
| `03_quality_reports/` | `data/reports/` |
| `04_python_pipeline/` | `data_pipeline/` |
| `05_documentation/` | `docs/data_pipeline/research/` |
| `06_work_handoff/` | `docs/data_pipeline/original_handoff/` |
| `manifest.json` | `docs/data_pipeline/original_research_manifest.json` |

The original historical `manifest.json`, source-provenance records and quality reports retain their **historical paths**;
use `docs/data_pipeline/original_file_path_mapping.json` to map them to active paths. These historical documents
are not a valid `northstar-prepared-data/v1` import manifest. The source bytes and their original SHA-256 hashes
remain unchanged, excluding four known incomplete hidden `.zhvi_*` download fragments (documented in the mapping).

Data-processing code was minimally adapted for the new directory layout with backward compatibility for
original fixture-root directories. Updated code is not byte-identical to the source-packet code; the original
pipeline ZIP hash and original member paths remain documented in `original_archive_provenance.json`.

**No external data retrieval or new financial forecasting has been performed in this relocation.**
