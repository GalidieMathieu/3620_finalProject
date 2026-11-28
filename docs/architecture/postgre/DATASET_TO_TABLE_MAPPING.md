# Dataset-to-table mapping

**v1.1 adapter reconciliation:** supplemental manifests pin each actual unchanged shared table file and its explicit release-owned FK selection/count, together with verified original source/artifact links. The mapping remains identity for all source columns. Three derived Instrument fields are added by the [versioned contract](../../../contracts/sql_ready/v1_1/README.md); original classifications remain unchanged. The 44 numerical-labelled releases with no eligible scalar rows are retained pending as research evidence; 36 numerical and 43 other releases have finalizable payloads. See `docs/database/CONTRACT_RECONCILIATION.json` for exact per-release files, hashes, roles, row selections and dispositions.

**November 15 table-file audit:** the canonical 24-file inventory and dependency order are in [IMPORT_EXECUTION_PLAN.md](../../database/IMPORT_EXECUTION_PLAN.md); every exact source-column/target-column/type/key mapping is in [STAGE1_AUDIT.json](../../database/STAGE1_AUDIT.json). These supplement the historical product mappings below. File validity does not pass the [release finalization and instrument vocabulary gate](ARCHITECTURE_AUDIT.md). No input bytes, source labels or release identifiers were changed.

This is a design mapping, not an import execution or publication approval. **All 52 primary processed analytical products have explicit target tables**:20 numerical products (12 historical plus 8 D2) and 32 D2 spatial products. Only 11 selected legacy v1 products currently match the existing contract/product policy; one historical FHFA state product is scope-blocked, all 8 D2 numerical products remain pending, and 32 spatial products require proposed PostGIS/adapter/guard work. Six relation products, three geographic reference products, eightnonadditivecandidate CSVs and four superseded/excluded groups are separately mapped. No user records are populated from public data.

The 51 independent source checks executed for this design were 19 numerical file SHA256 comparisons and 32 read-only SQL ite layer/count inspections; all passed. This is narrower than the earlier full data audit. Its existing findings remain relevant but are not new test execution. Existing active PostgreSQL state was not queried. The dataset counts/paths follow currently selected local manifest pointers, not old documents saying tax PDF is absent.

## Eligibility and release authority

| Status / class | Products | Meaning |
| --- | --- | --- |
| CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS | 11 | Selected market_import_drop manifest status validated and implemented policies; normal file verification/use warnings still apply. No new import executed. |
| BLOCKED_STATE_SCOPE_RESEARCH_ONLY | 1 | FHFA state 206 finite research observations exist; no approved state benchmark scope orpreparedv 1 file. |
| D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW | 8 | Exact 19 column research CSVs hapeisnotcurrent B2 source/metric/scope approval. Seven pending candidate entries; insurance 0 candidate. |
| DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW | 32 | GeoPackage source features map to proposed tables, not current scalar importer. |
| PROCESSED_RELATION /REFERENCE | 9 | Specializedfuturecontract/identifier/policy adapters; source cells artifact-only not second scalar import. |
| DERIVED_CANDIDATE | 8 | 73263 copied research observations across 7 non empty files;8 thinsuranceheaderonly. Do not count twice. |
| EXCLUDED_OR_SUPERSEDED | 4 | Partial legacy tax, two SAFMR vintages, in complete unselected D2 build; no eligible observations. |

Canonical finite scalar records across primary numerical storage are 201164 before use-specific flags:143983 D2 plus 57181 historical. The selected legacy bundle contains 56969 already represented derivatives;206 state FHFA+6 whole-Utah-County ACS explain the 212 outside that export. City/ZIP/metro aggregates and tax components/totals are not independent property samples. No copy ofraw/prepared/import drop/staging increases the unique quantity.

## Exact 19-column numerical mapping

Use existing 13 Market-data tables unchanged for currentv 1 products. A release additionally records its per-dataset contract/preparation/source version/fingerprint and ordered public artifact associations. File line is stored by current B2 as `MarketObservation.source_row_number`; original publisher row numbers remain separate insideobservation_metadata. A missing source cell produces no scalar row; preserved research CSV/quality artifact provides the missingnessdenominator.

| Contract field | Canonical target | Transform / identity / null rule |
| --- | --- | --- |
| source_code | DataSource.code; MarketDataset.source_id | Identity from reviewed product policy; no publisher/source alias by label |
| dataset_code | MarketDataset.code scoped by source | Whole D2 workflow ID is not a SQL release ID; one product/scope snapshot per DatasetRelease |
| series_key | MarketSeries.source_series_key | Unique within dataset; semantic UK also includes metric/geography/frequency/segment/adjustment/methodology |
| metric_code | MarketMetric.code;MarketSeries.metric_id | Definition,measurement_typeandnativeunit frozen; index/percent/fraction/rent meanings distinct |
| geography_namespace | Geography.namespace | Native namespace, never convert postal ZIP to ZCTA or Zillow city to Census place automatically |
| geography_code | Geography.external_code | Text preserves leading zeros/alphanumeric codes; tax county ordinal/area/extension distinct from FIPS |
| geography_name | Geography.name | Human label, not ajoin key |
| geography_level | Geography.level | Source-native hierarchy alias preserved, including ACS place as city contract alias with metadata; approved global extension future only |
| boundary_version | Geography.boundary_version | Unknown remains explicit unknown label; no inferred historical polygon |
| reference_date | MarketObservation.reference_date | Native weekly/monthly/quarterly/fiscal/survey label date, not acquisition/publish date |
| period_start | MarketObservation.period_start NULL when empty | Unknown bounds stay NULL; explicit survey 2020-24/FMR fiscal spans preserved |
| period_end | MarketObservation.period_end NULL when empty | Ordered when both known; fiscal future end is not forecast |
| value | MarketObservation.value numeric(34,18) | Exact Decimal, finite, no missing rows, no fill with 0, reject extra precision before cast |
| unit | MarketMetric.unit | Approved per metric; source percent 100 means 100 percent; taxfraction 0.008 not percent; price index not USD |
| frequency | MarketSeries.frequency | weekly/monthly/quarterly/annual/multi_year; no silentresampling |
| segment_code | MarketSeries.segment_code | Keep native mixed type/bedroom/SArow/entity total context; optional HousingSegment is only an explicit typed projection |
| seasonal_adjustment | MarketSeries.seasonal_adjustment | NSA column stays NSA even in adjusted Redfin source row |
| methodology_code | MarketSeries.methodology_code | Version/source method identity; changes create new semantic series |
| observation_metadata_json | MarketObservation.observation_metadata JSONB | Bounded finite object retains raw value,ACS90 percent MOE/sentinels,vintage,source period labels,source row,coverage flags,insurance terms and tax keys; large QA as artifacts |

`DataArtifact.sha256`deduplicates public bytes only. `ReleaseArtifact`links manifest/prepared/source/QA/geography artifacts per release, with position. Proposed AcquisitionEvent records separate receipt/retrieval events without treating importfirst_seen as actual publisher acquisition. URLs/retrieval times/source publication times are distinct andunknowns stay NULL. No credentials or private documents enter public artifacts.

## Primary processed numerical products

| Dataset ID | Exact chosen import/design input path | Existing research parent | Rows mapped / finite parent | Target | Current status |
| --- | --- | --- | --- | --- | --- |
| acs_2024_5year_four_full_counties | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/acs_2024_counties.csv` | `data/prepared/acs_2024_counties.csv` | 24 / 30 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| acs_2024_5year_northstar_places | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/acs_2024_places.csv` | `data/prepared/acs_2024_places.csv` | 403 / 403 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| fhfa_all_transactions_metro_nsa_1995q1_100 | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/fhfa_metro.csv` | `data/prepared/fhfa_metro.csv` | 728 / 728 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| fhfa_state | `data/prepared/fhfa_state.csv` | `data/prepared/fhfa_state.csv` | 206 / 206 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | BLOCKED_STATE_SCOPE_RESEARCH_ONLY |
| fred_cpiaucsl | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/fred_cpiaucsl.csv` | `data/prepared/fred_cpiaucsl.csv` | 956 / 956 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| fred_mortgage30us | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/fred_mortgage30us.csv` | `data/prepared/fred_mortgage30us.csv` | 2902 / 2902 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zhvi_city_uc_sfrcondo_tier_0_33_0_67_sm_sa_month | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zhvi_city.csv` | `data/prepared/zhvi_city.csv` | 18895 / 18895 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zhvi_metro_uc_sfrcondo_tier_0_33_0_67_sm_sa_month | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zhvi_metro.csv` | `data/prepared/zhvi_metro.csv` | 1219 / 1219 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zhvi_zip_uc_sfrcondo_tier_0_33_0_67_sm_sa_month | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zhvi_zip.csv` | `data/prepared/zhvi_zip.csv` | 25304 / 25304 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zori_city_uc_sfrcondomfr_sm_month | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zori_city.csv` | `data/prepared/zori_city.csv` | 2498 / 2498 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zori_metro_uc_sfrcondomfr_sm_month | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zori_metro.csv` | `data/prepared/zori_metro.csv` | 479 / 479 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zori_zip_uc_sfrcondomfr_sm_month | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zori_zip.csv` | `data/prepared/zori_zip.csv` | 3561 / 3561 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| redfin_county_monthly | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/redfin_county_monthly.csv` | `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897` | 60070 / 60070 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| redfin_metro_monthly | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/redfin_metro_monthly.csv` | `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897` | 23106 / 23106 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| redfin_price_drops_county_monthly | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/redfin_price_drops_county_monthly.csv` | `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897` | 9988 / 9988 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| hud_fmr_fy2027 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/hud_fmr_fy2027.csv` | `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897` | 65 / 65 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| hud_income_limits_fy2026 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/hud_income_limits_fy2026.csv` | `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897` | 325 / 325 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| utah_tax_area_rates_2025 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/utah_tax_area_rates_2025.csv` | `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897` | 5178 / 5178 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| utah_tax_components_2025 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/utah_tax_components_2025.csv` | `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897` | 45023 / 45023 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| insurance_hypothetical_2025 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/insurance_hypothetical_2025.csv` | `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897` | 228 / 228 | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |

Definitions,geography,units,natural keys and limits for each product:

### acs_2024_5year_four_full_counties

Measurement: {"median_household_income": 5, "median_owner_occupied_home_value": 5, "median_gross_rent": 5, "housing_units_total": 5, "housing_units_occupied": 5, "housing_units_vacant": 5}.

Units: {"usd_2024": 10, "usd_2024_per_month": 5, "units": 15}.

Geography / time grain: 5 source geographies;2024-12-31 to 2024-12-31.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### acs_2024_5year_northstar_places

Measurement: {"median_household_income": 68, "median_owner_occupied_home_value": 68, "median_gross_rent": 68, "housing_units_total": 68, "housing_units_occupied": 68, "housing_units_vacant": 68}.

Units: {"usd_2024": 136, "usd_2024_per_month": 68, "units": 204}.

Geography / time grain: 68 source geographies;2024-12-31 to 2024-12-31.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### fhfa_all_transactions_metro_nsa_1995q1_100

Measurement: {"FHFA_all_transactions_house_price_index": 824}.

Units: {"index_1995Q1_equals_100": 824}.

Geography / time grain: 4 source geographies;1977-03-31 to 2026-06-30.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### fhfa_state

Measurement: {"FHFA_all_transactions_house_price_index": 206}.

Units: {"index_1980Q1_equals_100": 206}.

Geography / time grain: 1 source geographies;1975-03-31 to 2026-06-30.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### fred_cpiaucsl

Measurement: {"consumer_price_index_all_urban_US": 957}.

Units: {"index_1982_84_equals_100": 957}.

Geography / time grain: 1 source geographies;1947-01-01 to 2026-09-01.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### fred_mortgage30us

Measurement: {"30yr_fixed_rate_mortgage_US": 2902}.

Units: {"percent_not_fraction": 2902}.

Geography / time grain: 1 source geographies;1971-04-02 to 2026-11-05.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### zillow_zhvi_city_uc_sfrcondo_tier_0_33_0_67_sm_sa_month

Measurement: {"ZHVI_typical_home_value": 19581}.

Units: {"usd_home_value": 19581}.

Geography / time grain: 61 source geographies;2000-01-31 to 2026-09-30.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### zillow_zhvi_metro_uc_sfrcondo_tier_0_33_0_67_sm_sa_month

Measurement: {"ZHVI_typical_home_value": 1284}.

Units: {"usd_home_value": 1284}.

Geography / time grain: 4 source geographies;2000-01-31 to 2026-09-30.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### zillow_zhvi_zip_uc_sfrcondo_tier_0_33_0_67_sm_sa_month

Measurement: {"ZHVI_typical_home_value": 28248}.

Units: {"usd_home_value": 28248}.

Geography / time grain: 88 source geographies;2000-01-31 to 2026-09-30.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### zillow_zori_city_uc_sfrcondomfr_sm_month

Measurement: {"ZORI_typical_observed_rent": 6345}.

Units: {"usd_monthly_rent": 6345}.

Geography / time grain: 45 source geographies;2015-01-31 to 2026-09-30.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### zillow_zori_metro_uc_sfrcondomfr_sm_month

Measurement: {"ZORI_typical_observed_rent": 564}.

Units: {"usd_monthly_rent": 564}.

Geography / time grain: 4 source geographies;2015-01-31 to 2026-09-30.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### zillow_zori_zip_uc_sfrcondomfr_sm_month

Measurement: {"ZORI_typical_observed_rent": 10152}.

Units: {"usd_monthly_rent": 10152}.

Geography / time grain: 72 source geographies;2016-04-30 to 2026-09-30.

Natural key: (dataset release,exact series semantic identity,reference_date).

Deduplication: Current 19 column derivative only; research parent not separately imported. Repeated release fingerprint NOOP..

Provenance: market_import_drop/manifest.json; ordered input_artifacts+geography/QA hashes; legacy raw bytes preserved.

Limits / required handling: CPI2025-10 missing; ACS2020-24/MOEs/sentinels; Zillow mixed type/bedrooms/legacy tiny decimal differences; FHFA index not USD; weekly PMMS not lender quote. Actual active DB state notqueried..


### redfin_county_monthly

Measurement: redfin_active_listings;redfin_age_of_inventory_days;redfin_average_sale_to_list_ratio;redfin_average_sale_to_original_list_ratio;redfin_homes_sold;redfin_inventory;redfin_inventory_over_60_days;redfin_median_days_on_market_days;redfin_median_new_listing_price;redfin_median_new_listing_price_per_sq_ft;redfin_median_sale_price_nsa;redfin_median_sale_price_per_sq_ft;redfin_months_of_supply;redfin_new_listings;redfin_off_market_in_one_week;redfin_off_market_in_two_weeks;redfin_pending_sales;redfin_percent_inventory_over_60_days;redfin_percent_off_market_in_one_week;redfin_percent_off_market_in_two_weeks;redfin_share_sold_above_list;redfin_share_sold_above_original_list;redfin_share_sold_at_list;redfin_share_sold_at_original_list;redfin_share_sold_below_list;redfin_share_sold_below_original_list.

Units: USD;USD/square_foot;count;days;months;percent.

Geography / time grain: redfin_county;2012-01-31 to 2026-10-31.

Natural key: (dataset release,series key,reference_date); segment/metric retain source column meaning.

Deduplication: Do not import candidate subset AND research as independent same-scope observations; choose approved scope/product release; exact source fingerprint..

Provenance: data/reports/acquired/manifest.json; original snapshot+QA+quarantine+metadata.

Limits / required handling: Current B2 SOURCES/POLICIESlackthis product/metric/namespace; all pending. Full 13 county/statewide research scope has no approvedv 1 scope. No import or publication authorized. Preserve percent units/SA-vs-NSA; Morgan 100.12 percent bounded sha re requires review;34 negative metro cells excluded..


### redfin_metro_monthly

Measurement: redfin_active_listings;redfin_age_of_inventory_days;redfin_average_sale_to_list_ratio;redfin_average_sale_to_original_list_ratio;redfin_homes_sold;redfin_inventory;redfin_inventory_over_60_days;redfin_median_days_on_market_days;redfin_median_new_listing_price;redfin_median_new_listing_price_per_sq_ft;redfin_median_sale_price_nsa;redfin_median_sale_price_per_sq_ft;redfin_months_of_supply;redfin_new_listings;redfin_off_market_in_one_week;redfin_off_market_in_two_weeks;redfin_pending_sales;redfin_percent_inventory_over_60_days;redfin_percent_off_market_in_one_week;redfin_percent_off_market_in_two_weeks;redfin_share_sold_above_list;redfin_share_sold_above_original_list;redfin_share_sold_at_list;redfin_share_sold_at_original_list;redfin_share_sold_below_list;redfin_share_sold_below_original_list.

Units: USD;USD/square_foot;count;days;months;percent.

Geography / time grain: redfin_metro;2012-01-31 to 2026-10-31.

Natural key: (dataset release,series key,reference_date); segment/metric retain source column meaning.

Deduplication: Do not import candidate subset AND research as independent same-scope observations; choose approved scope/product release; exact source fingerprint..

Provenance: data/reports/acquired/manifest.json; original snapshot+QA+quarantine+metadata.

Limits / required handling: Current B2 SOURCES/POLICIESlackthis product/metric/namespace; all pending. Full 13 county/statewide research scope has no approvedv 1 scope. No import or publication authorized. Preserve percent units/SA-vs-NSA; Morgan 100.12 percent bounded sha re requires review;34 negative metro cells excluded..


### redfin_price_drops_county_monthly

Measurement: redfin_average_size_of_price_drop;redfin_homes_sold_with_price_drops;redfin_percent_active_with_price_drops;redfin_percent_homes_sold_with_price_drops;redfin_price_drops.

Units: count;percent.

Geography / time grain: redfin_county;2012-01-31 to 2026-10-31.

Natural key: (dataset release,series key,reference_date); segment/metric retain source column meaning.

Deduplication: Do not import candidate subset AND research as independent same-scope observations; choose approved scope/product release; exact source fingerprint..

Provenance: data/reports/acquired/manifest.json; original snapshot+QA+quarantine+metadata.

Limits / required handling: Current B2 SOURCES/POLICIESlackthis product/metric/namespace; all pending. Full 13 county/statewide research scope has no approvedv 1 scope. No import or publication authorized. Preserve percent units/SA-vs-NSA; Morgan 100.12 percent bounded sha re requires review;34 negative metro cells excluded..


### hud_fmr_fy2027

Measurement: hud_gross_monthly_fmr_usd.

Units: USD/month.

Geography / time grain: hud_county;2027-09-30 to 2027-09-30.

Natural key: (dataset release,series key,reference_date); segment/metric retain source column meaning.

Deduplication: Do not import candidate subset AND research as independent same-scope observations; choose approved scope/product release; exact source fingerprint..

Provenance: data/reports/acquired/manifest.json; original snapshot+QA+quarantine+metadata.

Limits / required handling: Current B2 SOURCES/POLICIESlackthis product/metric/namespace; all pending. Full 13 county/statewide research scope has no approvedv 1 scope. No import or publication authorized. FY2027 gross policy rent; exactbedrooms 0-4 not 4+; no property-type joint..


### hud_income_limits_fy2026

Measurement: hud_annual_income_limit_usd;hud_area_median_family_income_usd.

Units: USD/year.

Geography / time grain: hud_county;2026-01-01 to 2026-01-01.

Natural key: (dataset release,series key,reference_date); segment/metric retain source column meaning.

Deduplication: Do not import candidate subset AND research as independent same-scope observations; choose approved scope/product release; exact source fingerprint..

Provenance: data/reports/acquired/manifest.json; original snapshot+QA+quarantine+metadata.

Limits / required handling: Current B2 SOURCES/POLICIESlackthis product/metric/namespace; all pending. Full 13 county/statewide research scope has no approvedv 1 scope. No import or publication authorized. FY2026 program year label not known effective bounds; not ACS observed income..


### utah_tax_area_rates_2025

Measurement: utah_tax_adopted_rate;utah_tax_certified_rate;utah_tax_proposed_rate.

Units: tax_fraction.

Geography / time grain: utah_tax_area;2025-12-31 to 2025-12-31.

Natural key: (dataset release,series key,reference_date); segment/metric retain source column meaning.

Deduplication: Do not import candidate subset AND research as independent same-scope observations; choose approved scope/product release; exact source fingerprint..

Provenance: data/reports/acquired/manifest.json; original snapshot+QA+quarantine+metadata.

Limits / required handling: Current B2 SOURCES/POLICIESlackthis product/metric/namespace; all pending. Full 13 county/statewide research scope has no approvedv 1 scope. No import or publication authorized. Taxfraction; county ordinal/area/extension/year; source ASOF not assessment year. Component vs area total distinct segment; no propertybillcertification..


### utah_tax_components_2025

Measurement: utah_tax_adopted_rate;utah_tax_certified_rate;utah_tax_proposed_rate.

Units: tax_fraction.

Geography / time grain: utah_tax_area;2025-12-31 to 2025-12-31.

Natural key: (dataset release,series key,reference_date); segment/metric retain source column meaning.

Deduplication: Do not import candidate subset AND research as independent same-scope observations; choose approved scope/product release; exact source fingerprint..

Provenance: data/reports/acquired/manifest.json; original snapshot+QA+quarantine+metadata.

Limits / required handling: Current B2 SOURCES/POLICIESlackthis product/metric/namespace; all pending. Full 13 county/statewide research scope has no approvedv 1 scope. No import or publication authorized. Taxfraction; county ordinal/area/extension/year; source ASOF not assessment year. Component vs area total distinct segment; no propertybillcertification..


### insurance_hypothetical_2025

Measurement: hypothetical_annual_insurance_premium_usd.

Units: USD/year.

Geography / time grain: postal_zip;2025-01-01 to 2025-01-01.

Natural key: (dataset release,series key,reference_date); segment/metric retain source column meaning.

Deduplication: Do not import candidate subset AND research as independent same-scope observations; choose approved scope/product release; exact source fingerprint..

Provenance: data/reports/acquired/manifest.json; original snapshot+QA+quarantine+metadata.

Limits / required handling: Current B2 SOURCES/POLICIESlackthis product/metric/namespace; all pending. Full 13 county/statewide research scope has no approvedv 1 scope. No import or publication authorized.228 hypotheticaloffers/92 unoffered; ZIP84123,84403,84631,84737; no personal quote;0 candidate observations..


## Primary spatial products: one layer identity, many source features

All 32 GeoPackages have onefeatureslayer and 3519167 total source features. Layer counts were read with SQL ite URI `mode=ro&immutable=1`, query_only and memory-only temp storage, without changing containers. No PostGIS creation or transformation occurred. Baseline PostgreSQL 16 image has no demonstrated PostGIS extension; proposed deployment/migrations remain future work.

| Source dataset ID | Exact GeoPackage path | Features | Native CRS | Target / current status |
| --- | --- | --- | --- | --- |
| parcels_basic_box_elder | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_box_elder.gpkg` | 53461 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_cache | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_cache.gpkg` | 60493 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_davis | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_davis.gpkg` | 128541 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_juab | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_juab.gpkg` | 16208 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_millard | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_millard.gpkg` | 17670 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_morgan | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_morgan.gpkg` | 8627 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_rich | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_rich.gpkg` | 11809 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_salt_lake | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_salt_lake.gpkg` | 398629 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_sanpete | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_sanpete.gpkg` | 12064 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_summit | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_summit.gpkg` | 43908 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_utah | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_utah.gpkg` | 285970 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_wasatch | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_wasatch.gpkg` | 32248 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_basic_weber | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_weber.gpkg` | 115622 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_box_elder | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_box_elder.gpkg` | 46730 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_cache | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_cache.gpkg` | 76763 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_davis | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_davis.gpkg` | 152563 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_juab | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_juab.gpkg` | 15259 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_millard | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_millard.gpkg` | 27255 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_morgan | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_morgan.gpkg` | 14072 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_rich | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_rich.gpkg` | 18027 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_salt_lake | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_salt_lake.gpkg` | 399432 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_sanpete | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_sanpete.gpkg` | 12976 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_summit | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_summit.gpkg` | 37294 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_utah | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_utah.gpkg` | 289858 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_wasatch | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_wasatch.gpkg` | 31843 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| parcels_lir_weber | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_weber.gpkg` | 153163 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| address_49057 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49057.gpkg` | 118445 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| address_49011 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49011.gpkg` | 142416 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| address_49035 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49035.gpkg` | 541141 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| address_49029 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49029.gpkg` | 5481 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| address_49049 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49049.gpkg` | 249494 | EPSG:3857 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |
| utah_tax_areas_2025 | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/utah_tax_areas_2025.gpkg` | 1705 | EPSG:26912 native; optional analysis EPSG26912 | market_data_spatial_layer +market_data_spatial_feature /FUTURE_POSTGIS_ADAPTER |

Spatial field mapping applies to eachphysicalproduct, with originalattribute dictionaries retained in the catalog:

| Source field | Canonical target | Rule |
| --- | --- | --- |
| Source descriptor source_id/path/CRS/geometry_mode/source_fields | SpatialLayer(source_id,artifact_id,native_srid,geometry_mode,descriptor) | Per prepared source/release; never global property identity |
| features storageF ID | No global business key | StorageF ID is not native OBJECT ID; sourceidentifierkindrecordsoriginalO ID ortruefallbackF ID |
| ns_record_id /ns_source_oid | SpatialFeature(source_record_id,source_oid) | Exact source namespace and snapshot; UNIQUE(layer,record id), not UNIQUE(PARCEL_ID) |
| Source geometry | SpatialFeature.native_geom/native_srid | Prepared representation in native CRS; usually EPSG3857, state tax EPSG26912. Native CRS geometry isnot necessarilyoriginaltruecurve; native curves remain raw artifact. |
| Optional reviewed analysis geometry | SpatialFeature.analysis_geom geometry(Geometry,26912) | Explicit transform/representationlineage only; no Make Valid/repair or financial approval by mere conversion |
| All native attributes inclparcel/address/value/class/district/building fields | SpatialFeature.native_attributes JSONB | Preserve original types/nulls/zeros/county names, not re map assessed-market field in to current price or taxable basis |
| ns_source_vintage | SpatialFeature.source_vintage | Source ASOF/label only; not assessment year |
| ns_geometry_missing /valid | SpatialFeature.geometry_missing /geometry_valid | Invalid retained, notdiscardedorrepaired; actual sample found 137 invalid source features |
| ns_county_boundary_checked/outside/crosses | SpatialFeature.county_boundary_checked/outside_source_county/crosses_county_boundary | Uncheckedcountyflagisnotacleanboundarypass |
| ns_display_candidate/ns_property_eligible/coverageclass | SpatialFeature.display_candidate/property_eligible +quality_details | All D2 property eligible false; show proxy/review status; no automatic geographic expansion |

Layer.native_srid andfeature.native_srid are tied by a composite FK; native geometry SRID matches, without forcingeverylayertooneoriginal CRS. Optional analysis geometry uses one SRID for safe GiST queries. Null/empty/invalid features are allowed in storage with quality flags; no financial geometry-useassurance. Basic/LIR layers overlap; parcels are not housing units, addressesnotuniquehouseholds. Publisher-linearized Utah Basic and Juab LIR remain explicitly different from archived native curves.

## Relationship and crosswalk products

| Exact input path | Rows / denominator | Canonical targets | Mapping / natural key | Limits |
| --- | --- | --- | --- | --- |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/address_parcel_matches.csv` | 1056977 | public.market_data_address_parcel_match;public.market_data_address_parcel_candidate | address_record_id->exact selected address feature; arraycandidate IDs->exact LIR features; explodeallcandidates; literal parcel ID/classification/approval retained; KEY:(relation release,address feature);(match,parcel feature) | 1056977 outcome rows not property ownership; candidateedgescountnotaddressrows; no fictitious FK by business ID |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/parcel_tax_candidates.csv` | 1009 | public.market_data_parcel_tax_group;public.market_data_parcel_tax_candidate_key | source_id->pinnedLIRlayer; county FIPS/ordinal/native Tax District/ASOF/rate year; representedparcel_featurescount; candidate keys->tax-year native Geography; KEY:(release,layer,tax district,source ASOF,rate year)NULL SNOTDISTINCT | 1009 group records not 1275235 individualcertifiedjoins; assessment year unverified |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/zip_to_county.csv` | 359 | public.market_data_zip_county_crosswalk | postal ZIP/county code->explicit native Geography; direction/year/quarterand 4 exact Decimal ratios; ratio_origin_codepreserved; KEY:(release,direction,zipgeo,county geo,year,quarter) | Postal ZIP not ZCTA; directionorigindenominator ZIP; zero residential valid |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/county_to_zip.csv` | 359 | public.market_data_zip_county_crosswalk | Native county/ZIP codes and direction; same four ratios, differentorigindenominator; KEY:(release,direction,zipgeo,county geo,year,quarter) | Denominatorcounty; notreciprocalratio; no addresses/rental located |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/tax_nomenclature.csv` | 1704 | public.market_data_tax_nomenclature;public.market_data_geography | Native county ordinal/FIPS/area/extension/year->versioned tax geography; nomenclature text/source page/physicalrow retained; KEY:(release,source_row_number) | Preserved duplicate native keys; may be additional nomenclature-only geographies; no forced rate/polygon join |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/tax_rate_components_source_cells.csv` | 15104 | public.market_data_dataartifact;public.market_data_releaseartifact | Retain CSVs ourceartifact with blank certified/proposed/adopted cells; non blank cells already inutah_tax_components_2025; KEY:SHA256 artifact;ordered release artifact role | ARTIFACT_ONLY:second scalar import would duplicate 45023 component observations;289 blank cells retained in the file |

For addresscandidatearrays, a source address has one match outcome and zero/manycandidateedges; candidate count is not address count. Only verified source record IDs yield FKs; literal PARCEL_ID may be empty/duplicate and remains a sourceattribute. Classified identifier/spatial match isnot ownership/mailing/residency/tax proof.

The 1009 parcel-tax rows represent 1275235 LIR features in groupedcounts, not individual certified joins. Native candidate tax keys create/version explicit Geographies by tax year/county ordinal/area/extension; do not force an FK to 1705 tax polygons when the tax rate product has 1726 keys. Nomenclature-only keys may exist without a rate observation. All assessment/use flags remain false; ASOF2020/2024/2025/2026 cannot standinfor 2025 assessment year.

Directional postal ZIP/county ratiofields remain exact numeric(38,30), with pre-castrejection ifevermoreprecision needed; currentsourcefits. Zero residential allocation is genuine; origin totals verifiedbytolerance 0.000001 at future staging; source year 2026 quarter 2. Do not merge ZIP and ZCTA; these proportions are not parcel/billing/rent attribution or a geographic containment certificate.

Tax source-component cells remain a source artifact preserving 289 blanksandoriginalpage/column identity. Their 45023 non blank scalar cells are already mapped fromutah_tax_components_2025; a second import of the source-cell CSV would duplicate them. No missing cell becomes 0. Tax Rate zeros in shapefile are placeholders and never loaded as adopted rates.

## Geographic reference and derived/candidate products

| Path | Classification | Target | Limits / deduplication |
| --- | --- | --- | --- |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/redfin_county_monthly.csv` | PENDING_DERIVED_SUBSET_NO_NEW_DATA | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | Same native definition as parent, narrower approved-scope candidates;Exact parent rows; add zero independent observations;Not promoted to import drop. Header-only insurance CSV is notaseventh/eighthnonemptyproduct. |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/redfin_metro_monthly.csv` | PENDING_DERIVED_SUBSET_NO_NEW_DATA | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | Same native definition as parent, narrower approved-scope candidates;Exact parent rows; add zero independent observations;Not promoted to import drop. Header-only insurance CSV is notaseventh/eighthnonemptyproduct. |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/redfin_price_drops_county_monthly.csv` | PENDING_DERIVED_SUBSET_NO_NEW_DATA | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | Same native definition as parent, narrower approved-scope candidates;Exact parent rows; add zero independent observations;Not promoted to import drop. Header-only insurance CSV is notaseventh/eighthnonemptyproduct. |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/hud_fmr_fy2027.csv` | PENDING_DERIVED_SUBSET_NO_NEW_DATA | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | Same native definition as parent, narrower approved-scope candidates;Exact parent rows; add zero independent observations;Not promoted to import drop. Header-only insurance CSV is notaseventh/eighthnonemptyproduct. |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/hud_income_limits_fy2026.csv` | PENDING_DERIVED_SUBSET_NO_NEW_DATA | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | Same native definition as parent, narrower approved-scope candidates;Exact parent rows; add zero independent observations;Not promoted to import drop. Header-only insurance CSV is notaseventh/eighthnonemptyproduct. |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/utah_tax_area_rates_2025.csv` | PENDING_DERIVED_SUBSET_NO_NEW_DATA | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | Same native definition as parent, narrower approved-scope candidates;Exact parent rows; add zero independent observations;Not promoted to import drop. Header-only insurance CSV is notaseventh/eighthnonemptyproduct. |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/utah_tax_components_2025.csv` | PENDING_DERIVED_SUBSET_NO_NEW_DATA | public.market_data_marketobservation(value,reference_date,period_start,period_end,observation_metadata) via MarketSeries/Metric/Geography/Release | Same native definition as parent, narrower approved-scope candidates;Exact parent rows; add zero independent observations;Not promoted to import drop. Header-only insurance CSV is notaseventh/eighthnonemptyproduct. |
| `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/insurance_hypothetical_2025.csv` | EMPTY_NO_OBSERVATIONS | Retain artifact only; no fake DatasetRelease observations | Same native definition as parent, narrower approved-scope candidates;Exact parent rows; add zero independent observations;Not promoted to import drop. Header-only insurance CSV is notaseventh/eighthnonemptyproduct. |
| `data/prepared/approved_municipalities.csv` | REFERENCE_DESIGN_ONLY_REVIEW_CURRENT_POLICY | public.market_data_coverage_policy/coverage_rule;geography_relation | 69 candidates 56 originalunconditional 13 boundary review; currentD2displaypolicy69mustremainseparate;UsecurrentD2metadata/geography.json to interpret policy; preserve historical flags as provenance, do not import two policies as one;No automatic current municipal/Census place/Zillow identity equivalence; reference adapter only. |
| `data/prepared/approved_zip_candidates.csv` | REFERENCE_DESIGN_ONLY_REVIEW_CURRENT_POLICY | public.market_data_coverage_rule;geography_relation | 101 approxpostal ZIP candidates 49 originalunconditional 52 review; noZCTAorparcelapproval;UsecurrentD2metadata/geography.json to interpret policy; preserve historical flags as provenance, do not import two policies as one;No automatic current municipal/Census place/Zillow identity equivalence; reference adapter only. |
| `data/prepared/customer_coverage.geojson` | REFERENCE_DESIGN_ONLY_REVIEW_CURRENT_POLICY | public.market_data_spatial_layer/spatial_feature;coverage_policy | Derived historical approximate coverage geometry; notexactlegal/parcelboundary;UsecurrentD2metadata/geography.json to interpret policy; preserve historical flags as provenance, do not import two policies as one;No automatic current municipal/Census place/Zillow identity equivalence; reference adapter only. |

CurrentD2`metadata/geography.json`must be processed as a versioned reference policy: fourfullcounties plus approvednorthernUtahCountymunicipalities throughProvo; current69municipaldisplayentriesretain13boundaryreviewflags. Historical56unconditionalmunicipal/49ZIPflagsarenot thesame ascurrentdisplaypolicy. Sourcecounty/municipal/ZIPGeoJSON linksto sourcefeatures/Geographies need reliableversionedidentifiers, never namesalone. Unknownhistorical Zillowboundaries remainunknown;Censusplacecontractcityalias remains labeled.

## Excluded, blocked and deliberately unmapped observations

| ID / path | Disposition | Reason |
| --- | --- | --- |
| tax_area_2025 / `data/prepared/tax_area_2025_Morgan_BROWSER_EXCERPT_ONLY.csv` | SUPERSEDED_PARTIAL_BLOCKED | 4browser-transcribedrowsmatchnewheldcompletePDF; notcompletecoverage |
| hud_safmr_gis_fy2026 / `_data_acquisition_staging/01_downloads/rental_benchmarks/hud_safmr_gis_fy2026/features_000000000.json` | EXCLUDED_MISSING_KEYS | 368/368ZCTA_IDmissing |
| hud_safmr_fy2027 / `_data_acquisition_staging/01_downloads/rental_benchmarks/FY27_safmrs.xlsx.part` | NOT_ACQUIRED_EMPTY | 0bytes |
| d2-d7717bad6d5c0479a4987b19 / `data/prepared/acquired/d2-d7717bad6d5c0479a4987b19/` | UNSELECTED_DIAGNOSTIC_DUPLICATE | No completed selected manifest; numerical/relationsduplicates |

Quarantined 34 negative adjusted Redfin levels are retained only as public source/quality artifacts, not observations. Morgan Redfin 100.12%share requires explicit quality review before future acceptance; do not auto-clamp/round or silentlyusewarning_accepted. ACS special/censored values and missing MOE need annotation-aware use policy; retain original tokens/uncertainty. Missing October 2025 CPI is not fabricated. Pastvalidatedreleasesstayimmutable; a laterqualitycorrection requires reviewed new release/policy, not rewriting history.

The full official 2025 tax PDF already exists; the old partial Morgan excerpt isnot a reason to download it again. Staging is retained D1 workspace,not a newacquisitionwave. Both SAFMR vintages remainunusablefor this pipeline (missing keys/empty workbook); no fictional ZIP FMR scalar rows.

## Data required by features but not locally measured

No suitable local equity/bond/RE IT total-return, specialistasset, cash/Treasuryyield history, typed bedroom comparable-rent, room/ADU/furnished/nightlyrent, bookedoccupancy, representativeproperty operating events, unemployment/wages or current legal/tax-rulecorpus was established. Proposedinstrument/ref/quote/rule/scenario tables define what future actual sources or private user records mustsupply; they do not fillmissingmeasurements. The full F01-F32 input matrix and prior audit provenance are linked in README.md. Globalpublicinvestments do not require a national home price database; external property comparisons can use actual user provided facts.

All full source D1 original files and source-method documents are preserved by public DataArtifact/ReleaseArtifact references and proposed AcquisitionEvent receiptlineage. More than 100 pagedsourcefilesfor a spatial product may require explicitly reviewed future adapter limits/external checksum retention policy; do notloosenexistingv 1 limitsglobally orcreateartificialarchives/collectors now. Publicbytesdeduplication does not merge source identities/acquisition receipts. Private evidence belongs only tocustomer_evidence_document.

## Canonical target inventory (all73mapped product/candidate/reference/excluded entries)

This explicit list is the canonical resolution of any abbreviated table/model aliases above. An empty targetlist means deliberately excluded observations, not an unregistered table. No rows were imported.

| Dataset / role | Exact local input | Canonical target tables | Status |
|---|---|---|---|
| acs_2024_5year_four_full_counties /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/acs_2024_counties.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| acs_2024_5year_northstar_places /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/acs_2024_places.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| fhfa_all_transactions_metro_nsa_1995q1_100 /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/fhfa_metro.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| fhfa_state /PRIMARY_NUMERICAL | `data/prepared/fhfa_state.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | BLOCKED_STATE_SCOPE_RESEARCH_ONLY |
| fred_cpiaucsl /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/fred_cpiaucsl.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| fred_mortgage30us /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/fred_mortgage30us.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zhvi_city_uc_sfrcondo_tier_0_33_0_67_sm_sa_month /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zhvi_city.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zhvi_metro_uc_sfrcondo_tier_0_33_0_67_sm_sa_month /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zhvi_metro.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zhvi_zip_uc_sfrcondo_tier_0_33_0_67_sm_sa_month /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zhvi_zip.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zori_city_uc_sfrcondomfr_sm_month /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zori_city.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zori_metro_uc_sfrcondomfr_sm_month /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zori_metro.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| zillow_zori_zip_uc_sfrcondomfr_sm_month /PRIMARY_NUMERICAL | `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/observations/zori_zip.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | CURRENT_V1_CONTRACT_POLICY_SUPPORTED_WITH_USE_LIMITS |
| redfin_county_monthly /PRIMARY_NUMERICAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/redfin_county_monthly.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| redfin_county_monthly /DERIVED_CANDIDATE | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/redfin_county_monthly.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | PENDING_DERIVED_SUBSET_NO_NEW_DATA |
| redfin_metro_monthly /PRIMARY_NUMERICAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/redfin_metro_monthly.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| redfin_metro_monthly /DERIVED_CANDIDATE | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/redfin_metro_monthly.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | PENDING_DERIVED_SUBSET_NO_NEW_DATA |
| redfin_price_drops_county_monthly /PRIMARY_NUMERICAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/redfin_price_drops_county_monthly.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| redfin_price_drops_county_monthly /DERIVED_CANDIDATE | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/redfin_price_drops_county_monthly.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | PENDING_DERIVED_SUBSET_NO_NEW_DATA |
| hud_fmr_fy2027 /PRIMARY_NUMERICAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/hud_fmr_fy2027.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| hud_fmr_fy2027 /DERIVED_CANDIDATE | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/hud_fmr_fy2027.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | PENDING_DERIVED_SUBSET_NO_NEW_DATA |
| hud_income_limits_fy2026 /PRIMARY_NUMERICAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/hud_income_limits_fy2026.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| hud_income_limits_fy2026 /DERIVED_CANDIDATE | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/hud_income_limits_fy2026.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | PENDING_DERIVED_SUBSET_NO_NEW_DATA |
| utah_tax_area_rates_2025 /PRIMARY_NUMERICAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/utah_tax_area_rates_2025.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| utah_tax_area_rates_2025 /DERIVED_CANDIDATE | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/utah_tax_area_rates_2025.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | PENDING_DERIVED_SUBSET_NO_NEW_DATA |
| utah_tax_components_2025 /PRIMARY_NUMERICAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/utah_tax_components_2025.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| utah_tax_components_2025 /DERIVED_CANDIDATE | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/utah_tax_components_2025.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | PENDING_DERIVED_SUBSET_NO_NEW_DATA |
| insurance_hypothetical_2025 /PRIMARY_NUMERICAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/research/insurance_hypothetical_2025.csv` | `public.market_data_marketobservation`, `public.market_data_marketseries`, `public.market_data_marketmetric`, `public.market_data_geography`, `public.market_data_datasetrelease`, `public.market_data_dataartifact`, `public.market_data_releaseartifact` | D2_PENDING_PRODUCT_SCOPE_POLICY_AND_SOURCE_QUALITY_REVIEW |
| insurance_hypothetical_2025 /DERIVED_CANDIDATE | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/approved_scope_candidates/insurance_hypothetical_2025.csv` | `public.market_data_dataartifact` | EMPTY_NO_OBSERVATIONS |
| parcels_basic_box_elder /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_box_elder.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_cache /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_cache.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_davis /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_davis.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_juab /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_juab.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_millard /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_millard.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_morgan /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_morgan.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_rich /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_rich.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_salt_lake /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_salt_lake.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_sanpete /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_sanpete.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_summit /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_summit.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_utah /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_utah.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_wasatch /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_wasatch.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_basic_weber /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_basic_weber.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_box_elder /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_box_elder.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_cache /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_cache.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_davis /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_davis.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_juab /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_juab.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_millard /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_millard.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_morgan /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_morgan.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_rich /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_rich.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_salt_lake /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_salt_lake.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_sanpete /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_sanpete.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_summit /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_summit.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_utah /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_utah.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_wasatch /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_wasatch.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| parcels_lir_weber /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/parcels_lir_weber.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| address_49057 /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49057.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| address_49011 /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49011.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| address_49035 /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49035.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| address_49029 /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49029.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| address_49049 /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/address_49049.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| utah_tax_areas_2025 /PRIMARY_SPATIAL | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/spatial/utah_tax_areas_2025.gpkg` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature` | DESIGN_MAPPED_REQUIRES_POSTGIS_CONTRACT_ADAPTER_AND_REVIEW |
| address_parcel_matches /PROCESSED_RELATION | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/address_parcel_matches.csv` | `public.market_data_address_parcel_match`, `public.market_data_address_parcel_candidate` | DESIGN_MAPPED_REQUIRES_RELATION_ADAPTER_AND_REVIEW |
| parcel_tax_candidates /PROCESSED_RELATION | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/parcel_tax_candidates.csv` | `public.market_data_parcel_tax_group`, `public.market_data_parcel_tax_candidate_key` | DESIGN_MAPPED_REQUIRES_RELATION_ADAPTER_AND_REVIEW |
| zip_to_county /PROCESSED_RELATION | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/zip_to_county.csv` | `public.market_data_zip_county_crosswalk` | DESIGN_MAPPED_REQUIRES_RELATION_ADAPTER_AND_REVIEW |
| county_to_zip /PROCESSED_RELATION | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/county_to_zip.csv` | `public.market_data_zip_county_crosswalk` | DESIGN_MAPPED_REQUIRES_RELATION_ADAPTER_AND_REVIEW |
| tax_nomenclature /PROCESSED_RELATION | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/tax_nomenclature.csv` | `public.market_data_tax_nomenclature`, `public.market_data_geography` | DESIGN_MAPPED_REQUIRES_RELATION_ADAPTER_AND_REVIEW |
| tax_rate_components_source_cells /PROCESSED_RELATION | `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/relations/tax_rate_components_source_cells.csv` | `public.market_data_dataartifact`, `public.market_data_releaseartifact` | ARTIFACT_ONLY_NO_SECOND_SCALAR_IMPORT |
| approved_municipalities /PROCESSED_REFERENCE | `data/prepared/approved_municipalities.csv` | `public.market_data_coverage_policy`, `public.market_data_coverage_rule`, `public.market_data_geography_relation` | REFERENCE_DESIGN_ONLY_REVIEW_CURRENT_POLICY |
| approved_zip_candidates /PROCESSED_REFERENCE | `data/prepared/approved_zip_candidates.csv` | `public.market_data_coverage_rule`, `public.market_data_geography_relation` | REFERENCE_DESIGN_ONLY_REVIEW_CURRENT_POLICY |
| customer_coverage /PROCESSED_REFERENCE | `data/prepared/customer_coverage.geojson` | `public.market_data_spatial_layer`, `public.market_data_spatial_feature`, `public.market_data_coverage_policy` | REFERENCE_DESIGN_ONLY_REVIEW_CURRENT_POLICY |
| tax_area_2025 /EXCLUDED_OR_SUPERSEDED | `data/prepared/tax_area_2025_Morgan_BROWSER_EXCERPT_ONLY.csv` | NONE - no observation import | SUPERSEDED_PARTIAL_BLOCKED |
| hud_safmr_gis_fy2026 /EXCLUDED_OR_SUPERSEDED | `_data_acquisition_staging/01_downloads/rental_benchmarks/hud_safmr_gis_fy2026/features_000000000.json` | NONE - no observation import | EXCLUDED_MISSING_KEYS |
| hud_safmr_fy2027 /EXCLUDED_OR_SUPERSEDED | `_data_acquisition_staging/01_downloads/rental_benchmarks/FY27_safmrs.xlsx.part` | NONE - no observation import | NOT_ACQUIRED_EMPTY |
| d2-d7717bad6d5c0479a4987b19 /EXCLUDED_OR_SUPERSEDED | `data/prepared/acquired/d2-d7717bad6d5c0479a4987b19/` | NONE - no observation import | UNSELECTED_DIAGNOSTIC_DUPLICATE |
