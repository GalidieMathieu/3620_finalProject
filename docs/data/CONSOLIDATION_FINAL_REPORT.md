# Northstar consolidation final report - 2026-11-15

**File contracts: PASS. Original-to-final reconciliation: PASS. Unique source bytes lost: 0.** No PostgreSQL import, migration, active-record change or publication was executed. Existing ERDs and application layout are preserved.

## Final data tree

```text
data/
  README.md
  raw/
    README.md
    alpha-vantage/
    blackrock/
    bls/
    budget-leases/
    census/
    damodaran/
    equity-real-estate/
    fema/
    fhfa/
    fred/
    homeriver/
    hud/
    kenneth-french/
    manual-37-city-package/
    manual-morgan-excerpt/
    maxx-property-management/
    redfin/
    rentalsource/
    sba/
    treasury/
    unknown-origin/
    utah-gis/
    utah-insurance/
    utah-property-solutions/
    utah-tax/
    vesta-property-management/
    vision-real-estate/
    wolfnest/
    zillow/
  sql_ready/v1/
    README.md
    manifest.json
    public/                  24 canonical table CSV.gz files
  prepared/                  preserved historical releases
  reports/                   original QA/provenance and execution receipts
  archive/
    foundation_checks/
    generated_caches/
    legacy_raw_evidence/
    processing_code/d2/
    research_packages/
    workspaces/
  incoming/
  relocation_index.json
```

Source files sit below their origin folders in `<hash-prefix>/<original-filename>` directories. Each origin has a README and machine-readable source manifest covering URLs, actual acquisition dates when known, original paths/timestamps, native formats/headers, coverage/definitions, rights, checksums and exact related PostgreSQL targets/outputs. Manual sources and assembled/reformatted representations retain their true origin.

## Actual quantities

| Quantity | Result |
|---|---:|
| Raw origin folders | 29 |
| Unique retained raw files/response objects | 1,027 |
| Original raw file locations | 2,030 |
| Exact duplicate raw copies reconciled | 1,003 |
| Original data/evidence files inventoried and reconciled | 5,104 |
| Distinct hash-verified final targets for those files | 2,860 |
| Verified old file locations retired | 4,015 |
| Redundant verified archive working copies removed | 1,231 |
| Distinct original data/evidence files archived | 744 |
| Additional protected old test/cache files archived | 249 |
| Frozen legacy orchestration scripts archived | 3 |
| Actual total archive files including generated material/code | 1,001 |
| Other generated cleanup ledger entries | 975 |
| Canonical table targets / import files | 24 / 24 |
| Implemented-core targets / proposed-schema targets | 9 / 15 |
| Retained conditional scenario specifications / deferred optional specifications | 22 / 10 |
| Missing or mismatched inventoried data/evidence files | 0 |
| Unchanged original B2 bundle files hash-verified | 117 |

Artifacts, file copies, table records and independent measurements are different denominators. The 1,027 raw objects include paged downloads, versions and retained responses; they are not 1,027 independent statistical datasets. The separate generated fixture/cache material does not count as source acquisition.

[DATA_RELOCATION_MANIFEST.csv](DATA_RELOCATION_MANIFEST.csv) maps every inventoried file to identical final SHA256/size, original metadata, disposition, target tables and known derived outputs. [DATASET_DISPOSITIONS.csv](DATASET_DISPOSITIONS.csv) supplies record/cell acceptance, exclusion, scope, precision, research and quarantine decisions. [HISTORICAL_PRODUCT_DISPOSITIONS.csv](HISTORICAL_PRODUCT_DISPOSITIONS.csv) separately reconciles the original architecture's 73 product/reference/subset mappings instead of assuming V4 superseded them. Protected cache and legacy code have additional pre-move/hash-verification ledgers.

## Import-ready records per existing table

Each canonical file is `data/sql_ready/v1/public/<table-name>.csv.gz`, in manifest dependency order. Proposed target tables and documented core extensions still require the next authorized database implementation.

| Existing canonical table | Validated records |
|---|---:|
| `public.market_data_dataartifact` | 1,404 |
| `public.market_data_datasource` | 18 |
| `public.market_data_geography` | 3,633 |
| `public.market_data_marketmetric` | 131 |
| `public.market_data_marketdataset` | 123 |
| `public.market_data_acquisition_event` | 359 |
| `public.market_data_datasetrelease` | 123 |
| `public.market_data_instrument` | 6 |
| `public.market_data_marketseries` | 56,009 |
| `public.market_data_coverage_policy` | 2 |
| `public.market_data_housing_segment` | 1,221 |
| `public.market_data_instrument_series` | 8 |
| `public.market_data_marketobservation` | 209,881 |
| `public.market_data_releaseartifact` | 1,609 |
| `public.market_data_spatial_layer` | 36 |
| `public.market_data_tax_nomenclature` | 1,704 |
| `public.market_data_zip_county_crosswalk` | 718 |
| `public.market_data_coverage_rule` | 170 |
| `public.market_data_parcel_tax_group` | 1,009 |
| `public.market_data_spatial_feature` | 3,519,788 |
| `public.market_data_address_parcel_match` | 1,056,977 |
| `public.market_data_geography_feature` | 230 |
| `public.market_data_parcel_tax_candidate_key` | 872 |
| `public.market_data_address_parcel_candidate` | 1,813,850 |

Total: **6,669,881 heterogeneous table records**. This includes 209,881 scalar observations, 3,519,788 spatial features, dimensions, source receipts and candidate edges; it is not an independent-source count. All 69 documented tables are classified in [POSTGRES_TABLE_MAPPING.md](POSTGRES_TABLE_MAPPING.md); application/runtime-owned tables receive no fabricated imports.

## Reference/provenance completion

The files include the original county/municipal/approximate-postal-ZIP reference geometry (592 features), the declared V4 FEMA reference representation (29 features), 230 literal-source geography/feature candidate links, 359 receipt-based acquisition contexts, 1,221 source-defined housing segments and 20 retained HUD area benchmarks. These add no downloads.

UGRC source identifiers remain distinct from Census places, Zillow IDs and ZCTAs. FEMA's imported reference is explicitly labeled its existing reprojected EPSG4326 representation; original publisher EPSG3857 bytes remain retained. No geometry repair or property/financial eligibility approval was introduced. Acquisition contexts retain actual evidenced dates/outcomes and are not independent successful-download counts. Housing type/bedroom marginals are not combined into a fabricated joint cube; exact four bedrooms remains distinct from open-ended categories.

Manual monthly report end dates are calendar labels, not claims of future observed rents or complete-month sampling. Source capture/view dates and explicit interpretation flags remain in metadata. HUD fiscal dates are policy labels. Quoted yields, prices, survey/policy/asking rents and restricted return proxies remain distinct.

## Feature scope

Retained IDs: **F01-F17, F21, F23, F25, F29, F30**. Rent-versus-buy remains retained with actual user rent/purchase, tax, insurance, HOA, utilities and financing values. Named-property room/ADU/rental cases require actual user quotes/bids/permissions. Stress cases are deterministic assumptions.

Deferred IDs: **F18, F19, F20, F22, F24, F26, F27, F28, F31, F32**. Original specifications, shared services/table designs and ERDs remain intact. See [CURRENT_FEATURE_SCOPE](../implementation/CURRENT_FEATURE_SCOPE.md) and [DEFERRED_FEATURES](../implementation/DEFERRED_FEATURES.md). This is data/implementation scope; the app remains a B2 backend plus health-only frontend shell. No unsupported feature navigation/routes existed to remove.

Three garage-category offers remain excluded from housing use; invalid/mock entries, unresolved Damodaran discrepancies, suppression/missingness, uncertain tax/geographic joins and research-rights restrictions remain. No rent, return, address, tax-year relationship, permission or probability was fabricated.

## Schema mismatches and integration limits

- Existing series choices omit `daily` and `snapshot`: native Treasury daily quotes and one-time listing/city snapshots remain preserved research artifacts until a minimal existing-choice extension is reviewed.
- Some exact adjusted-price ratios exceed `numeric(34,18)`. They were not rounded; review a minimal precision extension if those exact values must become observations.
- Native respondent/appraisal/loan facts lack an existing lossless fact table and remain linked research artifacts. FHFA aggregate native units/suppression remain research-only until interpretation is cleared; generic scalar storage is possible without inventing a parallel table.
- Fifteen populated targets are proposed in the existing architecture; PostGIS, their migrations, payload/lifecycle guards and current B2 product-policy expansion were not installed. The new table-file contract is separate from the frozen B2 bundle.
- Unknown local/manual homepages remain empty non-NULL VARCHAR under the SQL catalog. Review Django blank/input policy during integration; no official website was invented and new-row ORM full_clean was not run.

## Validation and preserved failure evidence

**PASS:** complete streamed checks of all 24 current table files for columns/types/nulls/precision/keys/uniques/FKs/relevant enums, SRID headers, same-dataset observations and relationship guards. The release-fingerprint metadata was then resealed with exact source/schema/scope identities and revalidated, with other file hashes unchanged. Added reference geometry was checked for closure, validity and bounds without repair; original D2 geometry flags were reused.

**PASS:** 114 pipeline tests after relocation, including 10 consolidation tests; 107 legacy preserved-file hashes; unchanged B2 file contract (11 validated/2 historically blocked datasets); repeated sealed-export NOOP; pinned formatting; all 5,104 original file dispositions; 249 protected cache archival hashes; three archived legacy-script hashes. Full evidence is in [SQL_READY_VALIDATION.md](SQL_READY_VALIDATION.md), `CONSOLIDATION_CHECKS.json` and saved execution receipts.

Resolved intermediate failures: initial projection enums; one pytest invocation from the wrong working directory; one legacy tax-excerpt reader using the old flat path; and the default CSV field-size limit on a large reference-geometry cell. Code/metadata projections were corrected, source bytes/ERDs remained unchanged and final checks passed. The earlier failures are retained, not waived.

**NOT RUN:** PostgreSQL/PostGIS integration, migrations/import/publication, live trigger/transaction enforcement, new-row Django ORM full_clean, exhaustive PostGIS ST_IsValid/source-reprojection checks, scenario/UI implementation and environment recreation from scratch. No isolated database was created or used.

## Retired and retained workspaces

The numbered D1 directories and pilot/full acquisition workspaces are retired from active use. Source originals live in origin folders; unique scripts/reports/manifests/decisions and preparation history are archived or checksum-reused. Historical manifests retain their paths/checksums and resolve through the explicit safe relocation adapter. The root V4 ZIP remains an archived request package.

`_data_acquisition_staging/` contains only **`.venv/` and README.md**. The environment is retained because recreation was not demonstrated. Root/pipeline environments are likewise retained with dependency specifications. Four protected test-cache directories were fully inventoried/archived and their 48 verified-empty directories removed without ACL changes. No protected cache remains. Existing `market_import_drop/` stays byte-for-byte unchanged for current B2 startup compatibility.

The three obsolete D2 root commands now issue explicit retirement notices instead of using deleted staging paths, rewriting historical reports or probing the database. Original code/timestamps are hash-preserved under `data/archive/processing_code/d2/` and listed in `LEGACY_SCRIPT_RELOCATION.csv`.

## Exact next PostgreSQL steps

Follow [POSTGRESQL_HANDOFF.md](POSTGRESQL_HANDOFF.md): review the existing schema and narrow mismatch decisions; implement the already designed models/migrations/PostGIS prerequisites in a separately authorized isolated database; revalidate manifest/catalog hashes; stage files in manifest order; reconcile natural identities/remap export-local IDs and every FK; test constraints/rollback/repeated-import NOOP; publish only through a separately authorized atomic lifecycle. Keep current B2 startup on its compatibility bundle until a new adapter/policy passes isolated integration. No new general acquisition or cleanup is required for the inventoried source set.
