# Archived acquisition workspaces

All 5,104 original scoped files were inventoried before moves, copied, hash-verified and reconciled. Retirement removed 4,015 old file locations and 1,231 verified redundant archive copies. Unique source bytes lost: **0**. Historical releases/manifests remain preserved.

| Original workspace | Final disposition |
|---|---|
| `_data_acquisition_staging/00_inventory`, `01_downloads`, `02_validation`, `03_preview`, `04_scripts` | Originals moved to source folders; unique inventory/QA/scripts/preview evidence under `data/archive/workspaces/` or an exact existing historical copy via ledger |
| `_data_acquisition_staging/northstar_expansion_pilot_2026_11/` | Retired from active use; original inputs in raw; unique scripts/research/quality/prepared evidence archived or checksum-reused |
| `_data_acquisition_staging/northstar_full_acquisition_2026_11/` | Retired from active use; original inputs/manual package in raw; quality/contracts/decisions/history retained through ledger |
| prior `data/raw/acquired/` task-based snapshots | Source originals centralized; immutable snapshot manifests/receipts/evidence retained under archive or equivalent verified existing paths |
| `.f0/` | Historical foundation evidence archived; not a source dataset |
| root V4 request ZIP | Archived research/instruction package, not an acquired dataset |

Archive trees are content-deduplicated preservation sets, not standalone runnable installations. `data/relocation_index.json` and the full relocation CSV reconstruct every original location/identity. Shared bytes are not duplicated simply to recreate an old directory. Historical manifests retain original paths and checksums; the local read adapter resolves them without rewriting sealed evidence. Experimental acquisition tools stay archived; reusable maintained preparation/export logic remains in `data_pipeline/northstar_data/` with the new consolidation tooling. No application uses archived workspaces as its data source.

The old staging `.venv/` is deliberately retained as an environment exception: offline recreation was not demonstrated. Existing root and pipeline environments are also retained, with dependency specifications preserved. Generated caches/bytecode are separately classified and cleaned only where reproducible; see `GENERATED_CLEANUP.csv` and `ENVIRONMENT_STATUS.json`. No dependency or source was downloaded.

The frozen `market_import_drop/` remains in place for current B2 startup compatibility. It is not a second active preparation target, and its duplicate packaged originals are explicitly accounted compatibility copies rather than additional acquisitions. The new SQL-ready release is separate and does not change startup/import behavior.

Protected-cache follow-up: all 249 old pytest/cache/fixture files (188,039 bytes) in four initially inaccessible directories were inventoried, copied and hash-verified into `data/archive/generated_caches/protected_tests/`. Verified obsolete copies and 48 empty directories were removed without ACL changes. No protected cache remains. See `PROTECTED_CACHE_RELOCATION.csv` and `PROTECTED_CACHE_RECONCILIATION.json`.

The three obsolete root D2 orchestration commands now issue explicit retirement notices. Their original code/timestamps are SHA256-preserved under `data/archive/processing_code/d2/` and recorded in `LEGACY_SCRIPT_RELOCATION.csv`. Current validation is `data_pipeline/consolidate.py validate`; historical reports are not rewritten by retired commands.

The protected old test caches were separately inventoried and archived (249 files, 188,039 bytes); 48 verified-empty directories were removed without ACL changes. No protected cache remains. The obsolete root D2 commands are retirement notices; three original script versions/timestamps are archived under `data/archive/processing_code/d2/` with a SHA256 ledger. Only the old staging virtual environment and README remain; environment recreation remains NOT RUN.
