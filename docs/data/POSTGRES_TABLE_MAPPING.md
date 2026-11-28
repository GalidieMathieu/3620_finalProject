# Mapping to the existing PostgreSQL architecture

Canonical target: [existing ERDs and table registry](../architecture/postgre/README.md). The schema/catalog/ERDs were not redesigned or changed. 69 canonical application/framework tables are considered; 24 receive external table files and 45 receive no fabricated external records.

| Table | Ready records | Canonical file |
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

Per-dataset semantic definitions, rights, input record/cell counts, accepted observations, source-coded/missing/scope/precision/frequency exclusions and target tables are in `DATASET_DISPOSITIONS.csv`. Counts distinguish native records from scalar cells. Every raw source object is also mapped to the SHA-unique artifact registry; artifact retention is not numerical-data approval.

## Relationships and provenance

DataSource -> MarketDataset -> DatasetRelease; Geography/Metric/Dataset -> MarketSeries -> MarketObservation with same-dataset release guard. ReleaseArtifact -> exact retained Artifact SHA. SpatialLayer -> SpatialFeature preserves native CRS/attributes/flags. AddressParcelMatch -> address feature; separate candidate edges -> same-county parcel features. ParcelTaxGroup retains grouped counts and unresolved year/classification; candidate keys -> native TaxArea Geography, never a certified parcel-tax join. ZIP/county links retain direction/year/quarter and exact ratios. Tax nomenclature keeps source-row identity. CoveragePolicy/Rule carries display flags, never property approval. InstrumentSeries projections retain source-defined research return conventions and no forecast authorization.

## Existing tables with no external imports

| Table | Disposition |
|---|---|
| `public.market_data_importrun` | NO_ELIGIBLE_EXTERNAL_ROWS_OR_RUNTIME_LIFECYCLE_OWNED |
| `public.market_data_validationissue` | NO_ELIGIBLE_EXTERNAL_ROWS_OR_RUNTIME_LIFECYCLE_OWNED |
| `public.market_data_datasetpublication` | NO_ELIGIBLE_EXTERNAL_ROWS_OR_RUNTIME_LIFECYCLE_OWNED |
| `public.market_data_publicationevent` | NO_ELIGIBLE_EXTERNAL_ROWS_OR_RUNTIME_LIFECYCLE_OWNED |
| `public.auth_user` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.django_content_type` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.auth_group` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.auth_permission` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.auth_user_groups` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.auth_user_user_permissions` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.auth_group_permissions` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.django_session` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.django_admin_log` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.django_migrations` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_profile` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_evidence_document` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_financial_account` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_account_balance` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_income_stream` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_expense` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_liability_terms` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_goal` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_budget` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_budget_line` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_goal_allocation` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_tax_profile` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.market_data_geography_relation` | NO_ELIGIBLE_EXTERNAL_ROWS_OR_RUNTIME_LIFECYCLE_OWNED |
| `public.customer_position` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_product_quote` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_property` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_property_unit` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_property_reference` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_property_quote` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_property_cost` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_business_case` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.customer_business_cashflow` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.simulation_scenario` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.simulation_revision` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.simulation_market_input` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.simulation_run` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.simulation_result` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.simulation_comparison` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.simulation_comparison_item` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.simulation_rule_evidence` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |
| `public.simulation_forecast_evaluation` | APPLICATION_OR_FRAMEWORK_OWNED_NO_EXTERNAL_ROWS |

## Documented schema mismatches

1. MarketSeries frequency currently omits `daily` and `snapshot`: native Treasury daily rates and one-time listing/Budget Leases snapshots are preserved research artifacts, not mislabeled annual/monthly observations. Recommend only the minimal existing-choice extension if the next database phase needs them.
2. MarketObservation `numeric(34,18)` cannot represent some exact vendor-adjusted ratios. Those values are not rounded. Review a minimal precision extension before loading those exact measurements; original bytes stay available.
3. Native PUMS respondents, weighted FHFA appraisal rows and SBA loans have no lossless existing fact table. They remain linked research artifacts. Do not invent parallel native tables during this task. Supported published scalar estimates and already-prepared summaries may use the existing observation model when source geography/definition fits.
4. Proposed spatial/relation/coverage/instrument tables, PostGIS and documented payload/lifecycle extensions are not current Django migrations. Implement the already documented architecture separately; file readiness does not mean current B2 accepts these products.
5. Local/manual/unknown homepages remain unknown empty non-NULL VARCHAR under the SQL catalog. Review Django blank/input-service policy during integration; no website was invented and new-row ORM full_clean was not executed.

Financial contexts retain source-defined US/developed-ex-US universes or the vendor's US-symbol reporting namespace; these are explicitly source-context aliases, not invented holdings geography or local customer coverage. Any future read policy must preserve that meaning.
