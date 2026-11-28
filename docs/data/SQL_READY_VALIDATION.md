# Executed SQL-ready validation

Final file-level result: **PASS**, 24 table files, 6,669,881 total heterogeneous table records. Counts are per-table records, not independent source observations.

| Table | Validated records | File |
|---|---:|---|
| `public.market_data_dataartifact` | 1,404 | `data/sql_ready/v1/public/market_data_dataartifact.csv.gz` |
| `public.market_data_datasource` | 18 | `data/sql_ready/v1/public/market_data_datasource.csv.gz` |
| `public.market_data_geography` | 3,633 | `data/sql_ready/v1/public/market_data_geography.csv.gz` |
| `public.market_data_marketmetric` | 131 | `data/sql_ready/v1/public/market_data_marketmetric.csv.gz` |
| `public.market_data_marketdataset` | 123 | `data/sql_ready/v1/public/market_data_marketdataset.csv.gz` |
| `public.market_data_acquisition_event` | 359 | `data/sql_ready/v1/public/market_data_acquisition_event.csv.gz` |
| `public.market_data_datasetrelease` | 123 | `data/sql_ready/v1/public/market_data_datasetrelease.csv.gz` |
| `public.market_data_instrument` | 6 | `data/sql_ready/v1/public/market_data_instrument.csv.gz` |
| `public.market_data_marketseries` | 56,009 | `data/sql_ready/v1/public/market_data_marketseries.csv.gz` |
| `public.market_data_coverage_policy` | 2 | `data/sql_ready/v1/public/market_data_coverage_policy.csv.gz` |
| `public.market_data_housing_segment` | 1,221 | `data/sql_ready/v1/public/market_data_housing_segment.csv.gz` |
| `public.market_data_instrument_series` | 8 | `data/sql_ready/v1/public/market_data_instrument_series.csv.gz` |
| `public.market_data_marketobservation` | 209,881 | `data/sql_ready/v1/public/market_data_marketobservation.csv.gz` |
| `public.market_data_releaseartifact` | 1,609 | `data/sql_ready/v1/public/market_data_releaseartifact.csv.gz` |
| `public.market_data_spatial_layer` | 36 | `data/sql_ready/v1/public/market_data_spatial_layer.csv.gz` |
| `public.market_data_tax_nomenclature` | 1,704 | `data/sql_ready/v1/public/market_data_tax_nomenclature.csv.gz` |
| `public.market_data_zip_county_crosswalk` | 718 | `data/sql_ready/v1/public/market_data_zip_county_crosswalk.csv.gz` |
| `public.market_data_coverage_rule` | 170 | `data/sql_ready/v1/public/market_data_coverage_rule.csv.gz` |
| `public.market_data_parcel_tax_group` | 1,009 | `data/sql_ready/v1/public/market_data_parcel_tax_group.csv.gz` |
| `public.market_data_spatial_feature` | 3,519,788 | `data/sql_ready/v1/public/market_data_spatial_feature.csv.gz` |
| `public.market_data_address_parcel_match` | 1,056,977 | `data/sql_ready/v1/public/market_data_address_parcel_match.csv.gz` |
| `public.market_data_geography_feature` | 230 | `data/sql_ready/v1/public/market_data_geography_feature.csv.gz` |
| `public.market_data_parcel_tax_candidate_key` | 872 | `data/sql_ready/v1/public/market_data_parcel_tax_candidate_key.csv.gz` |
| `public.market_data_address_parcel_candidate` | 1,813,850 | `data/sql_ready/v1/public/market_data_address_parcel_candidate.csv.gz` |

**PASS:** full streamed column/type/null/Boolean/date/time/JSON/numeric precision checks; primary/unique/FK constraints in a disposable local SQLite key store; relevant canonical enum checks; source/native EWKB SRID and layer SRID consistency; observation release/series same-dataset guard; address-kind and same-county parcel relationships; all property/assessment approval flags remain false. CSV checks do not run the application database. Source null/invalid geometry is preserved instead of silently repaired.

Original source/evidence lineage includes 1486 additional verified associations from the lineage stage. The final full streamed pass covers all current table files, including reference geometry, acquisition contexts, housing segments and area benchmarks. Release fingerprints were then resealed against ordered source/schema/scope identities, with the small metadata tables fully rechecked and all other file hashes unchanged. See `SQL_READY_METADATA_VALIDATION.json`, `REFERENCE_PROJECTION_RECONCILIATION.json` and the saved execution receipts.

**PASS:** 114 pipeline tests including 10 new consolidation tests. Run from `data_pipeline/`: `.venv/Scripts/python.exe -B -m pytest tests -q -p no:cacheprovider --basetemp=.cache/consolidation-regression-tests`. Additional post-relocation checks are recorded in `CONSOLIDATION_CHECKS.json`.

**Resolved failed checks:** initial instrument return-basis/native layer-kind export enums did not match the canonical registry. Generated projections were corrected, with unsupported statistic-to-instrument links removed; original data/ERDs were not changed. The initial failed receipt is retained at `data/reports/consolidation/initial_contract_validation.json`. One initial pytest invocation from the repository root failed package collection; the documented pipeline working directory passed. A post-relocation regression then exposed one legacy tax-excerpt reader using the retired flat path; its read adapter was corrected and all 114 tests passed again. The failed intermediate receipt is retained at `data/reports/consolidation/post_relocation_initial_test_failure.json`. The reference projection also initially hit the standard CSV field-size limit on a large retained geometry cell; the reader limit was corrected without changing data. No remaining final contract failure is waived.

**NOT RUN:** new-row Django ORM full_clean, PostgreSQL/PostGIS integration, migrations, live trigger/transaction enforcement, B2 policy expansion/publication, scenario/financial engine or frontend implementation, and exhaustive new ST_IsValid/source-reprojection checks. No isolated database was created or used. D2 source geometry-quality flags were reused; the added GeoJSON reference geometries received explicit Shapely validity/bounds checks without repair. Environment recreation from scratch was not performed, so environments are retained rather than claimed safely reproducible/deleted.

Quarantines/restrictions: three garage-category offers are excluded from housing use; native invalid/mock entries and unresolved Damodaran discrepancies remain excluded. Daily/snapshot, exact precision and unsupported native-grain blockers remain explicitly classified outside observation imports. These are preserved research inputs, not failed checks hidden in the SQL-ready files. Source coverage and licensing are not upgraded by a successful checksum.

Protected-cache follow-up: all 249 old pytest/cache/fixture files (188,039 bytes) in four initially inaccessible directories were inventoried, copied and hash-verified into `data/archive/generated_caches/protected_tests/`. Verified obsolete copies and 48 empty directories were removed without ACL changes. No protected cache remains. See `PROTECTED_CACHE_RELOCATION.csv` and `PROTECTED_CACHE_RECONCILIATION.json`.

The three obsolete root D2 orchestration commands now issue explicit retirement notices. Their original code/timestamps are SHA256-preserved under `data/archive/processing_code/d2/` and recorded in `LEGACY_SCRIPT_RELOCATION.csv`. Current validation is `data_pipeline/consolidate.py validate`; historical reports are not rewritten by retired commands.

The protected old test caches were separately inventoried and archived (249 files, 188,039 bytes); 48 verified-empty directories were removed without ACL changes. No protected cache remains. The obsolete root D2 commands are retirement notices; three original script versions/timestamps are archived under `data/archive/processing_code/d2/` with a SHA256 ledger. Only the old staging virtual environment and README remain; environment recreation remains NOT RUN.
