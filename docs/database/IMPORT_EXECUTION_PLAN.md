# Import execution plan ? resource-blocked execution

This is a complete input inventory, not an executed import. Stage 1 passes. The isolated import reached 19 committed files (278,164 rows), then host storage/Docker failed. All 24 files remain accounted for; see IMPORT_RESULTS.md for confirmed versus unverified outcomes. The intended schema is `public`.

Files are UTF-8 gzip CSV with exact ordered headers; the literal NULL token is the manifest value (one backslash followed by N). Empty text is distinct. Decimals remain exact, dates retain source meaning, Booleans are lowercase and geometry is source-native EWKB. File SHA256 values and byte sizes were independently checked.

## Inventory in manifest dependency order

| Order | Target in public | File rows | Input disposition |
|---:|---|---:|---|
| 1 | `market_data_dataartifact` | 1,404 | SQL_READY; pending, no publication approval |
| 2 | `market_data_datasource` | 18 | SQL_READY; pending, no publication approval |
| 3 | `market_data_geography` | 3,633 | SQL_READY; pending, no publication approval |
| 4 | `market_data_marketmetric` | 131 | SQL_READY; pending, no publication approval |
| 5 | `market_data_marketdataset` | 123 | SQL_READY; pending, no publication approval |
| 6 | `market_data_acquisition_event` | 359 | SQL_READY; pending, no publication approval |
| 7 | `market_data_datasetrelease` | 123 | SQL_READY; pending, no publication approval |
| 8 | `market_data_instrument` | 6 | RESEARCH_ONLY; pending, no publication approval |
| 9 | `market_data_marketseries` | 56,009 | SQL_READY; pending, no publication approval |
| 10 | `market_data_coverage_policy` | 2 | SQL_READY; pending, no publication approval |
| 11 | `market_data_housing_segment` | 1,221 | SQL_READY; pending, no publication approval |
| 12 | `market_data_instrument_series` | 8 | RESEARCH_ONLY; pending, no publication approval |
| 13 | `market_data_marketobservation` | 209,881 | SQL_READY; pending, no publication approval |
| 14 | `market_data_releaseartifact` | 1,609 | SQL_READY; pending, no publication approval |
| 15 | `market_data_spatial_layer` | 36 | SQL_READY; pending, no publication approval |
| 16 | `market_data_tax_nomenclature` | 1,704 | SQL_READY; pending, no publication approval |
| 17 | `market_data_zip_county_crosswalk` | 718 | SQL_READY; pending, no publication approval |
| 18 | `market_data_coverage_rule` | 170 | SQL_READY; pending, no publication approval |
| 19 | `market_data_parcel_tax_group` | 1,009 | SQL_READY; pending, no publication approval |
| 20 | `market_data_spatial_feature` | 3,519,788 | SQL_READY; pending, no publication approval |
| 21 | `market_data_address_parcel_match` | 1,056,977 | SQL_READY; pending, no publication approval |
| 22 | `market_data_geography_feature` | 230 | SQL_READY; pending, no publication approval |
| 23 | `market_data_parcel_tax_candidate_key` | 872 | SQL_READY; pending, no publication approval |
| 24 | `market_data_address_parcel_candidate` | 1,813,850 | SQL_READY; pending, no publication approval |

Total: **6,669,881** input rows in **24** files. These are heterogeneous grains; they are not 6.7 million scalar market observations.

## Exact mappings and identities

[STAGE1_AUDIT.json](STAGE1_AUDIT.json) contains every ordered source/target column, PostgreSQL type, nullability, PK/FK target, unique/natural key and conflict policy. Each source column maps to the identically named target column in the named table. Full target grain, checks, indexes, retention and provenance are in its `tables` entries. No implicit value conversion, rounding, geographic inference or ID reuse is authorized. The JSON includes all 69 table classifications.

For a fresh isolated database, explicit export IDs can be reconciled only after the adapter verifies emptiness and framework independence; update identity sequences afterward. For an existing database, stage separately, reconcile canonical natural keys and remap every dependent FK. Never use blind ID-based ON CONFLICT DO NOTHING. Serialize imports and record actual runtime ImportRun outcomes. SHA-identical successful imports should be a verified NOOP.

## Gate and eligibility

The former contract findings are resolved. Of 80 nominal numerical releases, 36 contain eligible scalar rows and 44 retain pending research evidence only. Forty-three other releases have their payload-specific contracts, giving 79 finalizable releases. Current finalization and remaining import execution are blocked by storage recovery; see the [current audit](../architecture/postgre/ARCHITECTURE_AUDIT.md). The sealed files contain research references, source flags and candidate relationships; SQL_READY describes file shape, not approval for customer display, property use or investing. Two instrument files are explicitly RESEARCH_ONLY.

Quarantined, blocked, duplicate-reused and excluded native/frequency/precision inputs remain in the original [dataset dispositions](../data/DATASET_DISPOSITIONS.csv) and manifest schema-mismatch list. They are not additional table files to force into numerical observations. No new acquisition or preparation is needed. Unavailable optional products must not displace valid B2 releases.

## Runtime/application-owned tables without external files

Customer and Simulation accounts, private finances, goals, quotes, scenarios, revisions, runs and results are application-owned. Authentication/session/admin tables are framework-owned. ImportRun/ValidationIssue and DatasetPublication/PublicationEvent describe real runtime activity. No fabricated external rows should populate them. The manifest separately accounts for every unpopulated table.

Business cases/cashflows and evaluated forecasts remain deferred. Existing instrument reference structures are needed by retained F04?F06/F25, while specialist investment features remain deferred. No APIs, engine or frontend work belongs in this task.

## Validation requirements before a real import can pass

Verify the sealed manifest/catalog/file checksums, exact schemas and eligibility; resolve release attestation; migrate and inspect the isolated PostgreSQL/PostGIS schema; stage in dependency order; compare every key/value/source identity; enforce same-dataset, owner/property, source-CRS and candidate relation guards; finalize only complete verified releases. Record inserted/reused/updated/rejected/skipped outcomes per file/release, then repeat imports, failure recovery, ORM/spatial queries and restart/reconstruction tests. Publication requires a separate explicit operational decision; import validation must not activate pending research by default.
