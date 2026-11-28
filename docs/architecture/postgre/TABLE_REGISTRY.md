# Canonical table registry

## November 15 v1.1 implementation amendment

The sealed catalog below is preserved byte-for-byte for existing exports. The effective canonical implementation is that baseline plus [schema_amendment.json](../../../contracts/sql_ready/v1_1/schema_amendment.json), applied by `effective_catalog()`. The amendment preserves every existing column and adds three Instrument columns: `identity_kind varchar(40) NOT NULL DEFAULT 'unspecified'`, `source_tradable boolean NULL`, `usage_restriction varchar(30) NOT NULL DEFAULT 'research_only'`. Asset-class vocabulary additionally accepts the literal `listed_real_estate`, `equity_us` and `equity_developed_ex_us` values. Research universes require source_tradable=false and research_only. Original classification/namespace/definition are never overwritten.

Payload roles and the explicit disposition of the 44 zero-observation numerical evidence releases are defined in the [v1.1 contract](../../../contracts/sql_ready/v1_1/README.md). Eligible release finalization is payload-specific; no numerical guard is disabled. This amendment supersedes the older audit caution and instrument vocabulary below without invalidating the sealed v1 inputs.

**November 15 audit supplement:** [STAGE1_AUDIT.json](../../database/STAGE1_AUDIT.json) contains a KEEP/MODIFY/ADD/DEFER classification for every table, preserving the complete definitions below. [ARCHITECTURE_AUDIT.md](ARCHITECTURE_AUDIT.md) records the unresolved release lifecycle and instrument vocabulary contracts. In particular, the instrument vocabulary below does not accept four literal SQL-ready rows; do not generate an enum migration from it before reconciliation. No catalog/ERD definition or live table was changed.

Design date: November 13,2026. Every table in every ERD has exactly one definition here. Physical schema is **public** through out, matching the default Django/PostgreSQL layout; domain prefixes are not separate data bases or schemas. SCHEMA_CATALOG.json is the machine-readable mirror used for consistency checking. Diagrams are selected-column views, never alternate definitions.

**69 unique tables =13 existing B2 +10 expected Django framework +46 proposed tables.** The proposed additions are design only. No live schema was queried, so framework physical details must be checked against installed Django 5.2.19 migrations before implementation; existing market fields come directly from repository AST/models and migrations. Proposed new columns on an existing table are explicitly marked.

## Global column, key and lifecycle conventions

- All timestamps are timestamptz, application storage/display in UTC; usertimezone is a preference. Dates remain native observation dates or documented fiscal/survey labels.
- PK/FK types are exact: implemented market and proposed domain IDs bigint; default auth_user and standard auth/content type/admin IDs integer; session key varchar 40. django_migrations bigint expected from configured BigAutoField. Do not convert existing user IDs to UU ID or swap auth.User.
- Nullability is independent of empty text. NONE means no declared default, APP means a Python/Django default rather than PostgreSQL DEFAULT, GENERATED means DB identity; proposed now()/literal defaults are SQL target proposals. updated_at must be set by future service on edits, not assumed automatic.
- Existing observations stay numeric(34,18), no precision rollback. Private money is proposed numeric(24,8); result/quantity precision explicitly listed. Reject NaN/Infinity and excess precision before PostgreSQL casts; never round silently. Percent columns mean 6.5=6.5 percent; tax source fractions remainfractions in MarketMetric unit. Currencychar 3 ISO code, no FX conversion without explicit dated source/assumption.
- JSON objects are validated against versioned schemas and finite values, bounded in bytes/depth; credentials/private-file bytes never stored there. Original source files remain checksummed artifacts when metadata exceeds a safe object bound. B2 metadata stays 16 KiB/depth 8; proposed snapshot objects have separately listed caps.
- FK on-delete labels below are Django service/ORM policy, not SQL keywords such as PROTECT. Existing Django SQL FKs are deferred NO ACTION; future implementation must explicitly preserve intended database actions. New composite ownership guards are additional deferred NO ACTION FKs, not a claim Django automatically emits composite Foreign Key DDL.
- Proposed private rows have immutable owner_user_id bound to authenticated user; parents expose UNIQUE(id,owner_user_id). Every reference to another private table also checks composite owner equality. Owner erasure deletes links/dependents before parents in one reviewed transaction. Nullable evidence pointers may be SET NULL by ORM before deferred guards check. Never erase public historical data when a user is deleted.
- Private owner-bound query sets plus database ownership constraints are mandatory. Model permissions/groups do not provide object ownership. RLS is a proposed defense-in-depth choice requiring connection-pool owner context; it is not currently installed or silently claimed necessary for current B2.
- Every FK has a B-tree lookup index unless a PK/UK/composite index already covers its prefix; avoid redundant auto-indexes at migration review. GiSTis reserved for spatial query geometries; no partitioning/extra database without measured need.
- Existing source/release triggers continue governing current numerical data. Proposed spatial/reference/relation children need equivalent release locks and finalized-snapshot immutability; new public rows and acquisition events are append-only after finalization. Public child rows are never arbitrary user-owned estimates.

## Central inventory

| Canonical name | Owner | Status / data class | PK | Purpose | Dependent view IDs |
|---|---|---|---|---|---|
| [`public.market_data_datasource`](#market-data-datasource) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Stable provider/source identity and attribution URLs. | 02, 03, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.market_data_marketdataset`](#market-data-marketdataset) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | One provider product and configured scope, not a file or entire workflow. | 02, 03, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.market_data_geography`](#market-data-geography) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Source-native geographic identity, level and boundary version. | 02, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.market_data_marketmetric`](#market-data-marketmetric) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | One explicit observed measurement definition/unit/type. | 05, 06, 07, 08, 09, 11, 12, 14, 15, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.market_data_marketseries`](#market-data-marketseries) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Exact dataset/metric/geography/frequency/segment/adjustment/methodology series identity. | 05, 06, 07, 08, 09, 11, 12, 14, 15, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.market_data_dataartifact`](#market-data-dataartifact) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Globally byte-deduplicated immutable public/source artifact and controlled storage key. | 05, 06, 07, 10, 12, 13, 14, 15, 16, F06, F08, F10, F11, F13, F14, F15, F16, F17, F18, F19, F20, F22, F23, F24, F31, F32 |
| [`public.market_data_datasetrelease`](#market-data-datasetrelease) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file. | 02, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.market_data_releaseartifact`](#market-data-releaseartifact) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Ordered many-artifact provenance associations with explicit roles. | 12 |
| [`public.market_data_marketobservation`](#market-data-marketobservation) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Exact finite scalar value for one release/series/date; absent observation is not 0. | 06, 08, 09, 11, 12, 14 |
| [`public.market_data_importrun`](#market-data-importrun) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Durable per-attempt importing audit distinct from source acquisition time. | 12 |
| [`public.market_data_validationissue`](#market-data-validationissue) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Bounded importer diagnostics and precise file/series/date issue location. | 12 |
| [`public.market_data_datasetpublication`](#market-data-datasetpublication) | market_data | EXISTING_B2 / public_market_or_reference | `dataset_id bigint` | One current validated release pointer per dataset, dataset_id is PK. | 09, 11, 12 |
| [`public.market_data_publicationevent`](#market-data-publicationevent) | market_data | EXISTING_B2 / public_market_or_reference | `id bigint` | Append-only initial/update/rollback publication history. | 12 |
| [`public.auth_user`](#auth-user) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `id integer` | Existing login identity and credential hash; retain configured default auth.User. | 01, 02, 03, 04, 05, 06, 07, 08, 10, 13, 14, 15, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.django_content_type`](#django-content-type) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `id integer` | Framework app/model identity for permissions/admin. | 01 |
| [`public.auth_group`](#auth-group) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `id integer` | Reusable Django role groups; do not duplicate in customer. | 01 |
| [`public.auth_permission`](#auth-permission) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `id integer` | Framework model permission definitions. | 01 |
| [`public.auth_user_groups`](#auth-user-groups) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `id bigint` | Framework many-to-many authorization membership. | 01 |
| [`public.auth_user_user_permissions`](#auth-user-user-permissions) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `id bigint` | Framework many-to-many authorization membership. | 01 |
| [`public.auth_group_permissions`](#auth-group-permissions) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `id bigint` | Framework many-to-many authorization membership. | 01 |
| [`public.django_session`](#django-session) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `session_key varchar(40)` | Server-side signed session payload; user identity embedded, not a relational FK. | 01 |
| [`public.django_admin_log`](#django-admin-log) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `id integer` | Framework administrative history; never copy financial values into logs. | 01 |
| [`public.django_migrations`](#django-migrations) | django_framework | FRAMEWORK_EXPECTED / authentication_or_framework | `id bigint` | Framework applied migration history, not an acquisition log. | 01 |
| [`public.customer_profile`](#customer-profile) | customer | PROPOSED / private_user | `owner_user_id integer` | One private onboarding/baseline preference record per existing auth user. | 02, 04, 05, 06, 07, 08, 13, 15, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.customer_evidence_document`](#customer-evidence-document) | customer | PROPOSED / private_user | `id bigint` | Owner-scoped private quote/contract/bill/deal evidence; never put user documents in public DataArtifact. | 03, 04, 05, 06, 07, 08, 10, 13, 14, 15, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.customer_financial_account`](#customer-financial-account) | customer | PROPOSED / private_user | `id bigint` | Normalized cash/savings/investment/retirement/property/debt account identity. | 03, 04, 05, 06, 07, 08, 13, 15, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.customer_account_balance`](#customer-account-balance) | customer | PROPOSED / private_user | `id bigint` | Dated owner-entered account balance snapshots; no fabricated price marks. | 03, 04, 05, 06, 07, 08, 15, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.customer_income_stream`](#customer-income-stream) | customer | PROPOSED / private_user | `id bigint` | Recurring or one-off income schedules independent of scenario assumptions. | 03, 04, 05, 06, 07, 08, 15, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.customer_expense`](#customer-expense) | customer | PROPOSED / private_user | `id bigint` | Recurring living expenses, existing residence rent and dated upcoming expenses. | 03, 04, 05, 06, 07, 08, 15, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.customer_liability_terms`](#customer-liability-terms) | customer | PROPOSED / private_user | `account_id bigint` | One currently recorded loan/debt term set per liability account; historical runs freeze copies. | 03, 04, 05, 06, 07, 08, 15, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.customer_goal`](#customer-goal) | customer | PROPOSED / private_user | `id bigint` | Goal targets and reserve/down-payment/retirement/savings priorities. | 04, 05, 06, 07, 08, 15, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.customer_budget`](#customer-budget) | customer | PROPOSED / private_user | `id bigint` | Saved dated budget plan; not a bank ledger. | 04 |
| [`public.customer_budget_line`](#customer-budget-line) | customer | PROPOSED / private_user | `id bigint` | Income/expense/goal allocation lines in one plan without copying market observations. | 04 |
| [`public.customer_goal_allocation`](#customer-goal-allocation) | customer | PROPOSED / private_user | `id bigint` | Explicit planned recurring amount from an account to a goal; owner-matched bridge. | 04, F02, F05, F06, F07, F26 |
| [`public.customer_tax_profile`](#customer-tax-profile) | customer | PROPOSED / private_user | `id bigint` | User-specific year/account/ownership tax facts; no embedded claim of current tax law. | 06, 08, 14, F06, F26, F27, F28, F31 |
| [`public.market_data_acquisition_event`](#market-data-acquisition-event) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Receipt-level acquisition lineage, separate from byte-deduplicated DataArtifact and importer attempts. | 12 |
| [`public.market_data_spatial_layer`](#market-data-spatial-layer) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | One immutable source layer per selected dataset release, not a unique-property population. | 06, 07, 10, 14, 16, F08, F10, F11, F13, F14, F15, F16, F17, F22, F23, F31 |
| [`public.market_data_spatial_feature`](#market-data-spatial-feature) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Source-snapshot feature with native geometry and attributes; not a stable economic property. | 06, 07, 10, 16 |
| [`public.market_data_geography_feature`](#market-data-geography-feature) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Versioned many-to-many link from source geography to documented boundary feature components. | 10 |
| [`public.market_data_geography_relation`](#market-data-geography-relation) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Explicit reviewed or candidate cross-namespace/overlapping geography mappings; no universal parent_id. | 10 |
| [`public.market_data_coverage_policy`](#market-data-coverage-policy) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Versioned customer-display/coverage policy with immutable evidence. | 02, 05, 06, 07, 08, 09, 10, 13, 14, 15, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.market_data_coverage_rule`](#market-data-coverage-rule) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Distinct display approval, boundary review and exact property-eligibility status per policy/geography. | 02, 09, 10 |
| [`public.market_data_address_parcel_match`](#market-data-address-parcel-match) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | One recorded confidence outcome per address and relation release. | 16 |
| [`public.market_data_address_parcel_candidate`](#market-data-address-parcel-candidate) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Exploded JSON-array candidate edges; preserve all alternatives without selecting ownership. | 16 |
| [`public.market_data_parcel_tax_group`](#market-data-parcel-tax-group) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Grouped district/vintage review result with represented parcel count, not per-property tax bill. | 14, 16, F08, F10, F11, F13, F14, F15, F16, F17, F22, F23, F31 |
| [`public.market_data_parcel_tax_candidate_key`](#market-data-parcel-tax-candidate-key) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Exploded native tax-key candidates linked only by verified tax-year/county/area/extension identity. | 14, 16, F08, F10, F11, F13, F14, F15, F16, F17, F22, F23, F31 |
| [`public.market_data_zip_county_crosswalk`](#market-data-zip-county-crosswalk) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Direction-specific postal ZIP/county allocation ratios with native source period. | 16 |
| [`public.market_data_tax_nomenclature`](#market-data-tax-nomenclature) | market_data | PROPOSED / public_reference_or_spatial | `id bigint` | Retained duplicate-native-key descriptions/page evidence without certifying applicability. | 14, 16 |
| [`public.market_data_housing_segment`](#market-data-housing-segment) | market_data | PROPOSED / public_reference_or_spatial | `series_id bigint` | Typed query projection of a source series segment; cannot create segmentation absent from source. | 06, 07, 09, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F30 |
| [`public.market_data_instrument`](#market-data-instrument) | market_data | PROPOSED_DEFERRED / public_reference_or_spatial | `id bigint` | Source-identified investment/cash/security reference; no fabricated prices or recommendations. | 03, 06, 08, 17, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F30, F31, F32 |
| [`public.market_data_instrument_series`](#market-data-instrument-series) | market_data | PROPOSED_DEFERRED / public_reference_or_spatial | `series_id bigint` | Explicit instrument-to-existing series attachment and return-definition metadata. | 08, 17, F02, F03, F04, F05, F06, F07, F09, F25, F26, F27, F32 |
| [`public.customer_position`](#customer-position) | customer | PROPOSED / private_user | `id bigint` | Dated holdings within an owner account; no portfolio recommendation engine. | 03, 08, F05, F06, F07, F09, F25, F26, F27 |
| [`public.customer_product_quote`](#customer-product-quote) | customer | PROPOSED / private_user | `id bigint` | Actual dated user-supplied deposit/investment/financing product terms; not a public benchmark. | 03, 06, 08, 17, F02, F03, F04, F05, F06, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F30, F31 |
| [`public.customer_property`](#customer-property) | customer | PROPOSED / private_user | `id bigint` | Private user subject/comparable property, including manually supplied out-of-state location. | 06, 07, 10, 13, 14, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F30, F31 |
| [`public.customer_property_unit`](#customer-property-unit) | customer | PROPOSED / private_user | `id bigint` | Individual room/ADU/rental unit within a user subject property, not a parcel subdivision. | 06, 07, 13, 14, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F30, F31 |
| [`public.customer_property_reference`](#customer-property-reference) | customer | PROPOSED / private_user | `id bigint` | Reviewed or candidate private-property/public-feature bridge; never inferred by shared labels. | 06, 07, 10 |
| [`public.customer_property_quote`](#customer-property-quote) | customer | PROPOSED / private_user | `id bigint` | Actual purchase/rent/room/ADU/unit quote or executed contract amount with date and definition. | 06, 07, 13, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F30 |
| [`public.customer_property_cost`](#customer-property-cost) | customer | PROPOSED / private_user | `id bigint` | Itemized tax/insurance/HOA/maintenance/capex/utilities/transaction/operating cost evidence or editable assumption. | 06, 07, 14, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F30, F31 |
| [`public.customer_business_case`](#customer-business-case) | customer | PROPOSED_DEFERRED / private_user | `id bigint` | Deferred private named-business/product deal facts, no representative return benchmark. | 17, F28 |
| [`public.customer_business_cashflow`](#customer-business-cashflow) | customer | PROPOSED_DEFERRED / private_user | `id bigint` | Dated actual/user-documented business revenue/expense/capex lines, separate from scenario results. | 17, F28 |
| [`public.simulation_scenario`](#simulation-scenario) | simulation | PROPOSED / private_simulation_result | `id bigint` | Owner saved/copyable decision container; real profile never mutated by simulation. | 05, 06, 07, 08, 13, 14, 15, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.simulation_revision`](#simulation-revision) | simulation | PROPOSED / private_simulation_result | `id bigint` | Immutable versioned input snapshot: household/property/portfolio facts, assumptions and evidence origins frozen. | 05, 06, 07, 08, 13, 14, 15, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.simulation_market_input`](#simulation-market-input) | simulation | PROPOSED / private_simulation_result | `id bigint` | Pin exact immutable release+series/date selector used by one snapshot input. | 05, 06, 08, 15, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.simulation_run`](#simulation-run) | simulation | PROPOSED / private_simulation_result | `id bigint` | Calculation attempt with engine/conventions/version/seed, not market import. | 05, 06, 07, 08, 15, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.simulation_result`](#simulation-result) | simulation | PROPOSED / private_simulation_result | `id bigint` | Typed monthly/summary derived outcome cells, never original MarketObservation. | 05, 06, 07, 08, 15, 17, F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28, F29, F30, F31, F32 |
| [`public.simulation_comparison`](#simulation-comparison) | simulation | PROPOSED / private_simulation_result | `id bigint` | Owner saved comparison of compatible run snapshots on common starting resources/time. | 05 |
| [`public.simulation_comparison_item`](#simulation-comparison-item) | simulation | PROPOSED / private_simulation_result | `id bigint` | Many runs reused across comparisons without copying output cells. | 05 |
| [`public.simulation_rule_evidence`](#simulation-rule-evidence) | simulation | PROPOSED / private_simulation_result | `id bigint` | Snapshot-specific authoritative/documented rules/permissions evidence and unresolved status. | 05, 07, 13, 14, F06, F13, F14, F15, F18, F19, F20, F23, F24, F31 |
| [`public.simulation_forecast_evaluation`](#simulation-forecast-evaluation) | simulation | PROPOSED_DEFERRED / private_simulation_result | `run_id bigint` | Deferred walk-forward model/evaluation metadata attached to a pinned run, separate from observed series. | 15, F32 |

## market_data_datasource

Physical name: `public.market_data_datasource`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Stable provider/source identity and attribution URLs.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `code` | `varchar(160)` | NO | NONE | UNIQUE | Preserved B2 field; see models/migrations for exact validators. |
| `name` | `varchar(255)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `homepage_url` | `varchar(2048)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `documentation_url` | `varchar(2048)` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `terms_url` | `varchar(2048)` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `access_method` | `varchar(20)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `created_at` | `timestamptz` | NO | APP:timezone.now; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |

### Relationships and cardinalities

- No declared relational FK. Do not infer relationships from session payloads, display labels or artifact strings.

### Uniqueness, checks and indexes

- UNIQUE(code)

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [choices_check('access_method', ('csv', 'api', 'published_file', 'permitted_html', 'local'), 'source_access_valid'),
                       nonempty_check('source_code_nonempty', 'code')]
```

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_marketdataset

Physical name: `public.market_data_marketdataset`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

One provider product and configured scope, not a file or entire workflow.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_id` | `bigint` | NO | NONE | FK -> public.market_data_datasource.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `code` | `varchar(160)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `name` | `varchar(255)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `description` | `text` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `source_url` | `varchar(2048)` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `methodology_url` | `varchar(2048)` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `configuration` | `jsonb` | NO | APP:dict; no SQL default |  | Object, finite values,16 KiB UTF8 bound, max depth 8, no credential keys; schema-specific metadata retained. |
| `active` | `boolean` | NO | APP:True; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |
| `last_checked_at` | `timestamptz` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `payload_kind` | `varchar(20)` | NO | 'numerical' |  | PROPOSED_ADDITION: numerical/spatial/relation/reference; existing datasets retain numerical. Immutable after registration. |

### Relationships and cardinalities

- `source_id`: child references exactly 1 `market_data_datasource`; one parent has 0..many `market_data_marketdataset` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- dataset_source_code_uniq:(source_id,code)

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [models.UniqueConstraint(fields=['source', 'code'], name='dataset_source_code_uniq'),
                       nonempty_check('dataset_code_nonempty', 'code'),
                       *json_checks('configuration', 'dataset_config')]
```

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

### Explicit proposed change to existing structure

- Add payload_kind default numerical and reviewed allowlist; include in future release fingerprint. Existing 13 table names/PKs and numeric precision preserved.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_geography

Physical name: `public.market_data_geography`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Source-native geographic identity, level and boundary version.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `namespace` | `varchar(100)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `external_code` | `varchar(160)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `name` | `varchar(255)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `level` | `varchar(16)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `state_code` | `varchar(16)` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `boundary_version` | `varchar(160)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `metadata` | `jsonb` | NO | APP:dict; no SQL default |  | Object, finite values,16 KiB UTF8 bound, max depth 8, no credential keys; schema-specific metadata retained. |

### Relationships and cardinalities

- No declared relational FK. Do not infer relationships from session payloads, display labels or artifact strings.

### Uniqueness, checks and indexes

- geography_identity_uniq:(namespace,external_code,boundary_version)

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [models.UniqueConstraint(fields=['namespace', 'external_code', 'boundary_version'], name='geography_identity_uniq'),
                       choices_check('level', ('metro', 'county', 'city', 'zip', 'zcta', 'tax_area', 'state', 'nation'), 'geography_level_valid'),
                       nonempty_check('geography_identity_nonempty', 'namespace', 'external_code', 'boundary_version'),
                       *json_checks('metadata', 'geography_meta')]
```

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

### Explicit proposed change to existing structure

- Optional future level=global for a source-documented global investment benchmark; never assign invented US/city coverage. No change to current geography identities; unsupported unknown scope blocks registration.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_marketmetric

Physical name: `public.market_data_marketmetric`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

One explicit observed measurement definition/unit/type.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `code` | `varchar(160)` | NO | NONE | UNIQUE | Preserved B2 field; see models/migrations for exact validators. |
| `name` | `varchar(255)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `definition` | `text` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `unit` | `varchar(80)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `measurement_type` | `varchar(80)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `metadata` | `jsonb` | NO | APP:dict; no SQL default |  | Object, finite values,16 KiB UTF8 bound, max depth 8, no credential keys; schema-specific metadata retained. |

### Relationships and cardinalities

- No declared relational FK. Do not infer relationships from session payloads, display labels or artifact strings.

### Uniqueness, checks and indexes

- UNIQUE(code)

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [nonempty_check('metric_identity_nonempty', 'code', 'unit', 'measurement_type'),
                       *json_checks('metadata', 'metric_meta')]
```

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_marketseries

Physical name: `public.market_data_marketseries`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Exact dataset/metric/geography/frequency/segment/adjustment/methodology series identity.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `dataset_id` | `bigint` | NO | NONE | FK -> public.market_data_marketdataset.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `metric_id` | `bigint` | NO | NONE | FK -> public.market_data_marketmetric.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `geography_id` | `bigint` | NO | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `source_series_key` | `varchar(255)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `frequency` | `varchar(16)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `segment_code` | `varchar(160)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `seasonal_adjustment` | `varchar(160)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `methodology_code` | `varchar(160)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `description` | `text` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `is_active` | `boolean` | NO | APP:True; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |

### Relationships and cardinalities

- `dataset_id`: child references exactly 1 `market_data_marketdataset`; one parent has 0..many `market_data_marketseries` rows through this FK. Children are optional until created, even for required FKs.
- `metric_id`: child references exactly 1 `market_data_marketmetric`; one parent has 0..many `market_data_marketseries` rows through this FK. Children are optional until created, even for required FKs.
- `geography_id`: child references exactly 1 `market_data_geography`; one parent has 0..many `market_data_marketseries` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- series_source_key_uniq:(dataset_id,source_series_key)
- series_identity_uniq:(dataset_id,metric_id,geography_id,frequency,segment_code,seasonal_adjustment,methodology_code)

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [
            models.UniqueConstraint(fields=['dataset', 'source_series_key'], name='series_source_key_uniq'),
            models.UniqueConstraint(fields=['dataset', 'metric', 'geography', 'frequency', 'segment_code',
                                            'seasonal_adjustment', 'methodology_code'], name='series_identity_uniq'),
            choices_check('frequency', ('weekly', 'monthly', 'quarterly', 'annual', 'multi_year'), 'series_frequency_valid'),
            nonempty_check('series_identity_nonempty', 'source_series_key', 'segment_code',
                           'seasonal_adjustment', 'methodology_code'),
        ]
        indexes = [models.Index(fields=['metric', 'geography'], name='series_metric_geo_idx')]
```
- Index: B-tree(geography_id) [Django FK index]
- Index: series_metric_geo_idx:(metric_id,geography_id)

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_dataartifact

Physical name: `public.market_data_dataartifact`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Globally byte-deduplicated immutable public/source artifact and controlled storage key.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `sha256` | `varchar(64)` | NO | NONE | UNIQUE | Preserved B2 field; see models/migrations for exact validators. |
| `storage_path` | `varchar(1024)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `kind` | `varchar(24)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `content_type` | `varchar(160)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `size_bytes` | `bigint` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. CHECK >=0. |
| `original_filename` | `varchar(255)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `source_url` | `varchar(2048)` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `first_seen_at` | `timestamptz` | NO | APP:timezone.now; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |
| `retrieved_at` | `timestamptz` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `metadata` | `jsonb` | NO | APP:dict; no SQL default |  | Object, finite values,16 KiB UTF8 bound, max depth 8, no credential keys; schema-specific metadata retained. |

### Relationships and cardinalities

- No declared relational FK. Do not infer relationships from session payloads, display labels or artifact strings.

### Uniqueness, checks and indexes

- UNIQUE(sha256)

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [choices_check('kind', ('raw_source', 'prepared', 'manifest', 'quality_report', 'geography_reference'), 'artifact_kind_valid'),
                       models.CheckConstraint(condition=Q(sha256__regex=r'^[a-f0-9]{64}$'), name='artifact_sha256_valid'),
                       nonempty_check('artifact_path_nonempty', 'storage_path'),
                       models.CheckConstraint(condition=~(Q(storage_path__contains=chr(92)) | Q(storage_path__regex='(^/|:|(^|/)[.][.]?(/|$)|//|/$)')), name='artifact_path_relative'),
                       *json_checks('metadata', 'artifact_meta')]
```

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_datasetrelease

Physical name: `public.market_data_datasetrelease`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Immutable complete per-dataset source/preparation snapshot; no mandatory single raw file.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `dataset_id` | `bigint` | NO | NONE | FK -> public.market_data_marketdataset.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `release_fingerprint` | `varchar(64)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `contract_version` | `varchar(100)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `preparation_version` | `varchar(160)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `source_version_label` | `varchar(255)` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `source_published_at` | `timestamptz` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `first_seen_at` | `timestamptz` | NO | APP:timezone.now; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |
| `validation_state` | `varchar(16)` | NO | APP:pending; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |
| `validation_summary` | `jsonb` | NO | APP:dict; no SQL default |  | Object, finite values,16 KiB UTF8 bound, max depth 8, no credential keys; schema-specific metadata retained. |
| `validated_at` | `timestamptz` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `created_at` | `timestamptz` | NO | APP:timezone.now; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |

### Relationships and cardinalities

- `dataset_id`: child references exactly 1 `market_data_marketdataset`; one parent has 0..many `market_data_datasetrelease` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- release_fingerprint_uniq:(dataset_id,release_fingerprint)

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [
            models.UniqueConstraint(fields=['dataset', 'release_fingerprint'], name='release_fingerprint_uniq'),
            choices_check('validation_state', ('pending', 'validated', 'rejected'), 'release_state_valid'),
            models.CheckConstraint(condition=Q(release_fingerprint__regex=r'^[a-f0-9]{64}$'), name='release_fingerprint_valid'),
            models.CheckConstraint(condition=~Q(validation_state='validated') | Q(validated_at__isnull=False), name='release_validated_timestamp'),
            nonempty_check('release_versions_nonempty', 'contract_version', 'preparation_version'),
            *json_checks('validation_summary', 'release_summary'),
        ]
        indexes = [models.Index(fields=['dataset', 'first_seen_at'], name='release_dataset_seen_idx')]
```
- Index: release_dataset_seen_idx:(dataset_id,first_seen_at)

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

### Explicit proposed change to existing structure

- Extend finalization guard by dataset payload_kind: manifest+prepared_observations for numerical; manifest+prepared_spatial/relations for corresponding payload. Retain pending-only staging, immutable finals, atomic publication and exact same-dataset scalar guards.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_releaseartifact

Physical name: `public.market_data_releaseartifact`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Ordered many-artifact provenance associations with explicit roles.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `artifact_id` | `bigint` | NO | NONE | FK -> public.market_data_dataartifact.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `role` | `varchar(24)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `position` | `integer` | NO | APP:0; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. CHECK >=0. |

### Relationships and cardinalities

- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_releaseartifact` rows through this FK. Children are optional until created, even for required FKs.
- `artifact_id`: child references exactly 1 `market_data_dataartifact`; one parent has 0..many `market_data_releaseartifact` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- release_artifact_role_uniq:(release_id,artifact_id,role)
- release_artifact_position_uniq:(release_id,role,position)

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [models.UniqueConstraint(fields=['release', 'artifact', 'role'], name='release_artifact_role_uniq'),
                       models.UniqueConstraint(fields=['release', 'role', 'position'], name='release_artifact_position_uniq'),
                       choices_check('role', ('source_input', 'prepared_observations', 'manifest', 'quality_report', 'geographic_reference'), 'release_artifact_role_valid')]
```
- Index: B-tree(artifact_id) [Django FK index]

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

### Explicit proposed change to existing structure

- Extend role CHECK/model choices with prepared_spatial and prepared_relations. Existing five numerical roles unchanged.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_marketobservation

Physical name: `public.market_data_marketobservation`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Exact finite scalar value for one release/series/date; absent observation is not 0.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `series_id` | `bigint` | NO | NONE | FK -> public.market_data_marketseries.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `reference_date` | `date` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `period_start` | `date` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `period_end` | `date` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `value` | `numeric(34,18)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `validation_status` | `varchar(24)` | NO | APP:valid; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |
| `source_row_number` | `bigint` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. CHECK >=0. |
| `observation_metadata` | `jsonb` | NO | APP:dict; no SQL default |  | Object, finite values,16 KiB UTF8 bound, max depth 8, no credential keys; schema-specific metadata retained. |

### Relationships and cardinalities

- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_marketobservation` rows through this FK. Children are optional until created, even for required FKs.
- `series_id`: child references exactly 1 `market_data_marketseries`; one parent has 0..many `market_data_marketobservation` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- observation_identity_uniq:(release_id,series_id,reference_date)

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [
            models.UniqueConstraint(fields=['release', 'series', 'reference_date'], name='observation_identity_uniq'),
            models.CheckConstraint(condition=Q(period_start__isnull=True) | Q(period_end__isnull=True) | Q(period_start__lte=F('period_end')), name='observation_period_order'),
            models.CheckConstraint(condition=Q(value__gte=Decimal('-9999999999999999.999999999999999999')) & Q(value__lte=Decimal('9999999999999999.999999999999999999')), name='observation_value_finite'),
            models.CheckConstraint(condition=Q(source_row_number__isnull=True) | Q(source_row_number__gte=1), name='observation_source_row_valid'),
            choices_check('validation_status', ('valid', 'warning_accepted'), 'observation_status_valid'),
            *json_checks('observation_metadata', 'observation_meta'),
        ]
        indexes = [models.Index(fields=['series', 'reference_date'], name='observation_series_date_idx')]
```
- Index: observation_series_date_idx:(series_id,reference_date)

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_importrun

Physical name: `public.market_data_importrun`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Durable per-attempt importing audit distinct from source acquisition time.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `dataset_id` | `bigint` | NO | NONE | FK -> public.market_data_marketdataset.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `release_id` | `bigint` | YES | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `status` | `varchar(16)` | NO | APP:running; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |
| `trigger` | `varchar(16)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `contract_version` | `varchar(100)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `preparation_version` | `varchar(160)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `started_at` | `timestamptz` | NO | APP:timezone.now; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |
| `finished_at` | `timestamptz` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `rows_examined` | `bigint` | NO | APP:0; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. CHECK >=0. |
| `observations_valid` | `bigint` | NO | APP:0; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. CHECK >=0. |
| `observations_missing` | `bigint` | NO | APP:0; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. CHECK >=0. |
| `observations_rejected` | `bigint` | NO | APP:0; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. CHECK >=0. |
| `summary` | `jsonb` | NO | APP:dict; no SQL default |  | Object, finite values,16 KiB UTF8 bound, max depth 8, no credential keys; schema-specific metadata retained. |
| `error_message` | `text` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |

### Relationships and cardinalities

- `dataset_id`: child references exactly 1 `market_data_marketdataset`; one parent has 0..many `market_data_importrun` rows through this FK. Children are optional until created, even for required FKs.
- `release_id`: child references 0..1 `market_data_datasetrelease`; one parent has 0..many `market_data_importrun` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [choices_check('status', ('running', 'validated', 'published', 'noop', 'rejected', 'failed'), 'import_status_valid'),
                       choices_check('trigger', ('startup', 'manual', 'scheduled', 'test'), 'import_trigger_valid'),
                       models.CheckConstraint(condition=Q(finished_at__isnull=True) | Q(finished_at__gte=F('started_at')), name='import_time_order'),
                       nonempty_check('import_versions_nonempty', 'contract_version', 'preparation_version'),
                       *json_checks('summary', 'import_summary')]
        indexes = [models.Index(fields=['dataset', 'started_at'], name='import_dataset_started_idx')]
```
- Index: B-tree(release_id) [Django FK index]
- Index: import_dataset_started_idx:(dataset_id,started_at)

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_validationissue

Physical name: `public.market_data_validationissue`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Bounded importer diagnostics and precise file/series/date issue location.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `run_id` | `bigint` | NO | NONE | FK -> public.market_data_importrun.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `severity` | `varchar(16)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `code` | `varchar(100)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `series_id` | `bigint` | YES | NONE | FK -> public.market_data_marketseries.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `reference_date` | `date` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `source_location` | `varchar(1024)` | YES | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `message` | `text` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |
| `details` | `jsonb` | NO | APP:dict; no SQL default |  | Object, finite values,16 KiB UTF8 bound, max depth 8, no credential keys; schema-specific metadata retained. |

### Relationships and cardinalities

- `run_id`: child references exactly 1 `market_data_importrun`; one parent has 0..many `market_data_validationissue` rows through this FK. Children are optional until created, even for required FKs.
- `series_id`: child references 0..1 `market_data_marketseries`; one parent has 0..many `market_data_validationissue` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [choices_check('severity', ('info', 'warning', 'error'), 'issue_severity_valid'),
                       nonempty_check('issue_code_nonempty', 'code'),
                       *json_checks('details', 'issue_details')]
        indexes = [models.Index(fields=['run', 'severity'], name='issue_run_severity_idx')]
```
- Index: B-tree(series_id) [Django FK index]
- Index: issue_run_severity_idx:(run_id,severity)

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## market_data_datasetpublication

Physical name: `public.market_data_datasetpublication`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

One current validated release pointer per dataset, dataset_id is PK.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `dataset_id` | `bigint` | NO | NONE | PK / FK -> public.market_data_marketdataset.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `active_release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `activated_at` | `timestamptz` | NO | APP:timezone.now; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |

### Relationships and cardinalities

- `dataset_id`: child references exactly 1 `market_data_marketdataset`; one parent has at most 1 `market_data_datasetpublication` rows through this FK. Children are optional until created, even for required FKs.
- `active_release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has at most 1 `market_data_datasetpublication` row by same-dataset+dataset PK invariant through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.
- Model clean()/same-dataset and 0002 PostgreSQL trigger guards apply.
- Index: B-tree(active_release_id) [Django FK index]

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

The active_release_idcardinality0..1 is derived from existing same-dataset guard and dataset primary key, not a newphysicalUNIQUEconstraint.

## market_data_publicationevent

Physical name: `public.market_data_publicationevent`. Owner: **market_data**. State: `EXISTING_B2`. Data class: `public_market_or_reference`.

Append-only initial/update/rollback publication history.

Justification/source: backend/apps/market_data/models.py; migrations/0001_initial.py,0002_integrity_guards.py,0003_exact_observation_precision.py

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `dataset_id` | `bigint` | NO | NONE | FK -> public.market_data_marketdataset.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `previous_release_id` | `bigint` | YES | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `new_release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `run_id` | `bigint` | YES | NONE | FK -> public.market_data_importrun.id; ORM PROTECT | Preserved B2 field; see models/migrations for exact validators. |
| `activated_at` | `timestamptz` | NO | APP:timezone.now; no SQL default |  | Preserved B2 field; see models/migrations for exact validators. |
| `reason` | `varchar(16)` | NO | NONE |  | Preserved B2 field; see models/migrations for exact validators. |

### Relationships and cardinalities

- `dataset_id`: child references exactly 1 `market_data_marketdataset`; one parent has 0..many `market_data_publicationevent` rows through this FK. Children are optional until created, even for required FKs.
- `previous_release_id`: child references 0..1 `market_data_datasetrelease`; one parent has 0..many `market_data_publicationevent` rows through this FK. Children are optional until created, even for required FKs.
- `new_release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_publicationevent` rows through this FK. Children are optional until created, even for required FKs.
- `run_id`: child references 0..1 `market_data_importrun`; one parent has 0..many `market_data_publicationevent` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.

Existing model constraint/index declaration (current B2, read as text; proposed patches below are separate):

```text
class Meta:
        constraints = [
            choices_check('reason', ('initial', 'update', 'rollback'), 'event_reason_valid'),
            models.CheckConstraint(condition=Q(previous_release__isnull=True) | ~Q(previous_release=F('new_release')), name='event_release_changes'),
            models.CheckConstraint(condition=Q(reason='initial', previous_release__isnull=True) | (~Q(reason='initial') & Q(previous_release__isnull=False)), name='event_initial_consistent'),
        ]
        indexes = [models.Index(fields=['dataset', 'activated_at', 'id'], name='event_dataset_time_idx')]
```
- Index: B-tree(previous_release_id) [Django FK index]
- Index: B-tree(new_release_id) [Django FK index]
- Index: B-tree(run_id) [Django FK index]
- Index: event_dataset_time_idx:(dataset_id,activated_at,id)

### Ownership and lifecycle

Immutable/protected source and release lineage. Finalized observations/links immutable; publication pointer mutable only with atomic append-only event. See DESIGN_DECISIONS.md.

Existing cross-dataset/release/publication invariants from migration 0002 also apply; they are not re created as a second schema. Read the concrete target patches in DESIGN_DECISIONS.md before extending any current choices or finalization triggers.

## auth_user

Physical name: `public.auth_user`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Existing login identity and credential hash; retain configured default auth.User.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; standard Django migration definitions (live DDL not queried)

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `integer` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `password` | `varchar(128)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `last_login` | `timestamptz` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `is_superuser` | `boolean` | NO | APP:False |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `username` | `varchar(150)` | NO | NONE | UNIQUE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `first_name` | `varchar(150)` | NO | APP:empty string |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `last_name` | `varchar(150)` | NO | APP:empty string |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `email` | `varchar(254)` | NO | APP:empty string |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `is_staff` | `boolean` | NO | APP:False |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `is_active` | `boolean` | NO | APP:True |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `date_joined` | `timestamptz` | NO | APP:timezone.now |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- No declared relational FK. Do not infer relationships from session payloads, display labels or artifact strings.

### Uniqueness, checks and indexes

- UNIQUE(user name)
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## django_content_type

Physical name: `public.django_content_type`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Framework app/model identity for permissions/admin.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; standard Django migration definitions (live DDL not queried)

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `integer` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `app_label` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `model` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- No declared relational FK. Do not infer relationships from session payloads, display labels or artifact strings.

### Uniqueness, checks and indexes

- UNIQUE(app_label,model)
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## auth_group

Physical name: `public.auth_group`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Reusable Django role groups; do not duplicate in customer.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; standard Django migration definitions (live DDL not queried)

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `integer` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(150)` | NO | NONE | UNIQUE | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- No declared relational FK. Do not infer relationships from session payloads, display labels or artifact strings.

### Uniqueness, checks and indexes

- UNIQUE(name)
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## auth_permission

Physical name: `public.auth_permission`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Framework model permission definitions.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; standard Django migration definitions (live DDL not queried)

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `integer` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(255)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `content_type_id` | `integer` | NO | NONE | FK -> public.django_content_type.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `codename` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `content_type_id`: child references exactly 1 `django_content_type`; one parent has 0..many `auth_permission` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(content_type_id,code name)
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.
- Index: B-tree(content_type_id)

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## auth_user_groups

Physical name: `public.auth_user_groups`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Framework many-to-many authorization membership.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; Django migration definitions and live isolated schema introspection; BigAutoField join identity retained

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `group_id` | `integer` | NO | NONE | FK -> public.auth_group.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `user_id`: child references exactly 1 `auth_user`; one parent has 0..many `auth_user_groups` rows through this FK. Children are optional until created, even for required FKs.
- `group_id`: child references exactly 1 `auth_group`; one parent has 0..many `auth_user_groups` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(user_id,group_id)
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.
- Index: B-tree(user_id)
- Index: B-tree(group_id)

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## auth_user_user_permissions

Physical name: `public.auth_user_user_permissions`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Framework many-to-many authorization membership.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; Django migration definitions and live isolated schema introspection; BigAutoField join identity retained

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `permission_id` | `integer` | NO | NONE | FK -> public.auth_permission.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `user_id`: child references exactly 1 `auth_user`; one parent has 0..many `auth_user_user_permissions` rows through this FK. Children are optional until created, even for required FKs.
- `permission_id`: child references exactly 1 `auth_permission`; one parent has 0..many `auth_user_user_permissions` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(user_id,permission_id)
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.
- Index: B-tree(user_id)
- Index: B-tree(permission_id)

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## auth_group_permissions

Physical name: `public.auth_group_permissions`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Framework many-to-many authorization membership.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; Django migration definitions and live isolated schema introspection; BigAutoField join identity retained

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `group_id` | `integer` | NO | NONE | FK -> public.auth_group.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `permission_id` | `integer` | NO | NONE | FK -> public.auth_permission.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `group_id`: child references exactly 1 `auth_group`; one parent has 0..many `auth_group_permissions` rows through this FK. Children are optional until created, even for required FKs.
- `permission_id`: child references exactly 1 `auth_permission`; one parent has 0..many `auth_group_permissions` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(group_id,permission_id)
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.
- Index: B-tree(group_id)
- Index: B-tree(permission_id)

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## django_session

Physical name: `public.django_session`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Server-side signed session payload; user identity embedded, not a relational FK.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; standard Django migration definitions (live DDL not queried)

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `session_key` | `varchar(40)` | NO | NONE | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `session_data` | `text` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `expire_date` | `timestamptz` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- No declared relational FK. Do not infer relationships from session payloads, display labels or artifact strings.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.
- Index: B-tree(expire_date)

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## django_admin_log

Physical name: `public.django_admin_log`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Framework administrative history; never copy financial values into logs.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; standard Django migration definitions (live DDL not queried)

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `integer` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `action_time` | `timestamptz` | NO | APP:timezone.now |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `object_id` | `text` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `object_repr` | `varchar(200)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `action_flag` | `smallint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `change_message` | `text` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `content_type_id` | `integer` | YES | NONE | FK -> public.django_content_type.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `content_type_id`: child references 0..1 `django_content_type`; one parent has 0..many `django_admin_log` rows through this FK. Children are optional until created, even for required FKs.
- `user_id`: child references exactly 1 `auth_user`; one parent has 0..many `django_admin_log` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.
- Index: B-tree(user_id)
- Index: B-tree(content_type_id)

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## django_migrations

Physical name: `public.django_migrations`. Owner: **django_framework**. State: `FRAMEWORK_EXPECTED`. Data class: `authentication_or_framework`.

Framework applied migration history, not an acquisition log.

Justification/source: backend/config/settings.py INSTALLED_APPS; backend/requirements.txt Django 5.2.19; standard Django migration definitions (live DDL not queried)

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `app` | `varchar(255)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(255)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `applied` | `timestamptz` | NO | APP:timezone.now |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- No declared relational FK. Do not infer relationships from session payloads, display labels or artifact strings.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.
- Framework validation and migration definitions govern exact live constraints; no application-owned replacement.

### Ownership and lifecycle

Framework-managed. User deletion through controlled private-data erasure, permission/group links cascade, sessions expire. Migrations retained.

## customer_profile

Physical name: `public.customer_profile`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

One private onboarding/baseline preference record per existing auth user.

Justification/source: Original product PDF pp 1-2,12; onboarding/main goal/location preferences.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `owner_user_id` | `integer` | NO | NONE | PK / FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `preferred_name` | `varchar(150)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `base_currency` | `char(3)` | NO | 'USD' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `timezone` | `varchar(100)` | NO | 'America/Denver' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `primary_goal_code` | `varchar(60)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `location_geography_id` | `bigint` | YES | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `onboarding_state` | `varchar(20)` | NO | 'not_started' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `onboarding_schema_version` | `integer` | NO | 1 |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `onboarding_answers` | `jsonb` | NO | '{}'::jsonb |  | Conditional questionnaire values, not secrets; max 64 KiB; known question IDs only. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `created_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `updated_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has at most 1 `customer_profile` rows through this FK. Children are optional until created, even for required FKs.
- `location_geography_id`: child references 0..1 `market_data_geography`; one parent has 0..many `customer_profile` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.
- onboarding_state IN('not_started','in_progress','complete'); primary_goal_code in documented goal families or NULL
- base_currency matches[A-Z]{3}; timezone IANA value validated by service
- location_geography_id is a chosen source identity, not address/property eligibility
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(location_geography_id)
- Index: B-tree(owner_user_id)
- Index: B-tree(location_geography_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_evidence_document

Physical name: `public.customer_evidence_document`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Owner-scoped private quote/contract/bill/deal evidence; never put user documents in public DataArtifact.

Justification/source: PDF privacy pp 11-12; audit actual property/product/deal input requirements.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `private_storage_key` | `varchar(1024)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `sha256` | `char(64)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `content_type` | `varchar(160)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `size_bytes` | `bigint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `document_kind` | `varchar(50)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `received_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_date` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `retention_until` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_evidence_document` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(owner_user_id,private_storage_key)
- UNIQUE(id,owner_user_id) [composite ownership target]
- sha256 lowercase 64 hex; size_bytes>=0; canonical relative private storage key, no traversal
- Files access-controlled/encrypted; no source URLs with credentials; kind quote/bill/lease/insurance/permit/business/other evidence; private retention policy explicit
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_financial_account

Physical name: `public.customer_financial_account`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Normalized cash/savings/investment/retirement/property/debt account identity.

Justification/source: PDF pp 1,4,8-9; F01-F07,F11,F29.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(150)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `account_kind` | `varchar(30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `institution_label` | `varchar(150)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `opened_on` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `closed_on` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `created_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_financial_account` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(owner_user_id,name)
- UNIQUE(id,owner_user_id) [composite ownership target]
- account_kind IN('cash','savings','cd','brokerage','retirement','loan','credit','mortgage','property','other')
- closed_on>=opened_on when both known; currency ISO4217 input
- No banking credentials, full account numbers or linked-bank transactions are proposed.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_account_balance

Physical name: `public.customer_account_balance`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Dated owner-entered account balance snapshots; no fabricated price marks.

Justification/source: PDF saved baseline; audit balances are private user inputs.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `account_id` | `bigint` | NO | NONE | FK -> public.customer_financial_account.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `balance_on` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `amount` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `valuation_basis` | `varchar(30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_account_balance` rows through this FK. Children are optional until created, even for required FKs.
- `account_id`: child references exactly 1 `customer_financial_account`; one parent has 0..many `customer_account_balance` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `customer_account_balance` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(account_id,owner_user_id) -> customer_financial_account(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(evidence_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(account_id,balance_on,valuation_basis)
- UNIQUE(id,owner_user_id) [composite ownership target]
- valuation_basis IN('statement','user_entered','documented_estimate'); currency inherited from account
- Negative source balances retained and interpreted by account kind; no universal balance>=0 assumption.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- amount: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(account_id,balance_on DESC)
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(account_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_document_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_income_stream

Physical name: `public.customer_income_stream`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Recurring or one-off income schedules independent of scenario assumptions.

Justification/source: PDF pp 1,4; F01,F07,F29.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `label` | `varchar(150)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `amount` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `income_basis` | `varchar(12)` | NO | 'net' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `cadence` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `start_on` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `end_on` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `is_active` | `boolean` | NO | true |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_income_stream` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- amount>=0; income_basis IN('net','gross'); cadence IN('weekly','biweekly','semimonthly','monthly','quarterly','annual','one_off')
- end_on>=start_on; gross income cannot be used as net without separate explicit deductions; schedules are user facts, not wage forecasts.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- amount: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_expense

Physical name: `public.customer_expense`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Recurring living expenses, existing residence rent and dated upcoming expenses.

Justification/source: PDF pp 1,4; F01,F08,F16,F29.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `label` | `varchar(150)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `category_code` | `varchar(60)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `amount` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `cadence` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `start_on` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `end_on` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `essential` | `boolean` | NO | true |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_expense` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- amount>=0; supported cadence as income_stream; end_on>=start_on
- Categories housing_rent/utilities/food/transport/insurance/debt_payment/other/upcoming must not cause double-counting liability minimums; source expense distinct from modeled property income.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- amount: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_liability_terms

Physical name: `public.customer_liability_terms`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

One currently recorded loan/debt term set per liability account; historical runs freeze copies.

Justification/source: PDF mortgage/debt definitions pp 4,8; F03,F11.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `account_id` | `bigint` | NO | NONE | PK / FK -> public.customer_financial_account.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `apr_percent` | `numeric(16,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `interest_convention` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `required_payment` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `remaining_term_months` | `integer` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `is_variable_rate` | `boolean` | NO | false |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `terms_as_of` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `account_id`: child references exactly 1 `customer_financial_account`; one parent has at most 1 `customer_liability_terms` rows through this FK. Children are optional until created, even for required FKs.
- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_liability_terms` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `customer_liability_terms` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(account_id,owner_user_id) -> customer_financial_account(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(evidence_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.
- apr_percent>=0; zero APR permitted; required_payment>=0; remaining_term_months>0 or NULL
- Account kind loan/credit/mortgage; account currency inherited; one-to-one owner equality
- interest_convention explicitly nominal_APR_monthly/effective_annual/contract_other; no silently using APY as APR
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- apr_percent: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- required_payment: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_document_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_goal

Physical name: `public.customer_goal`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Goal targets and reserve/down-payment/retirement/savings priorities.

Justification/source: PDF pp 1-4,9; F01,F02,F06,F07.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(150)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `goal_kind` | `varchar(30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `target_amount` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `target_on` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `target_reserve_months` | `numeric(10,4)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `priority` | `smallint` | NO | 0 |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `state` | `varchar(20)` | NO | 'active' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `created_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_goal` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- target_amount>=0; target_reserve_months>0 or NULL; priority>=0; state IN('active','paused','completed','archived')
- goal_kind IN('emergency','home_downpayment','retirement','saving','debt','comparison','other_documented')
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- target_amount: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- target_reserve_months: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_budget

Physical name: `public.customer_budget`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Saved dated budget plan; not a bank ledger.

Justification/source: PDF cashflow/paycheck allocation/dashboard pp 1-4; F01,F07.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(150)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `period_start` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `period_end` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `created_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_budget` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(owner_user_id,name,period_start)
- UNIQUE(id,owner_user_id) [composite ownership target]
- period_end>=period_start; overlapping named plans allowed, not automatically added
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_budget_line

Physical name: `public.customer_budget_line`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Income/expense/goal allocation lines in one plan without copying market observations.

Justification/source: Budget/paycheck allocation requirement; PDF pp 2,4.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `budget_id` | `bigint` | NO | NONE | FK -> public.customer_budget.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `category_code` | `varchar(60)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `line_kind` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `planned_amount` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `goal_id` | `bigint` | YES | NONE | FK -> public.customer_goal.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_budget_line` rows through this FK. Children are optional until created, even for required FKs.
- `budget_id`: child references exactly 1 `customer_budget`; one parent has 0..many `customer_budget_line` rows through this FK. Children are optional until created, even for required FKs.
- `goal_id`: child references 0..1 `customer_goal`; one parent has 0..many `customer_budget_line` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(budget_id,owner_user_id) -> customer_budget(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(goal_id,owner_user_id) -> customer_goal(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(budget_id,line_kind,category_code)
- UNIQUE(id,owner_user_id) [composite ownership target]
- planned_amount>=0; line_kind IN('income','expense','goal_allocation'); currency inherited from budget
- goal currency matches budget; category sources not auto-summed twice against recurring schedules
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- planned_amount: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(budget_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(goal_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_goal_allocation

Physical name: `public.customer_goal_allocation`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Explicit planned recurring amount from an account to a goal; owner-matched bridge.

Justification/source: PDF paycheck allocation/save target pp 2,4; F07.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `goal_id` | `bigint` | NO | NONE | FK -> public.customer_goal.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `account_id` | `bigint` | NO | NONE | FK -> public.customer_financial_account.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `monthly_amount` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_from` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_to` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_goal_allocation` rows through this FK. Children are optional until created, even for required FKs.
- `goal_id`: child references exactly 1 `customer_goal`; one parent has 0..many `customer_goal_allocation` rows through this FK. Children are optional until created, even for required FKs.
- `account_id`: child references exactly 1 `customer_financial_account`; one parent has 0..many `customer_goal_allocation` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(goal_id,owner_user_id) -> customer_goal(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(account_id,owner_user_id) -> customer_financial_account(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(goal_id,account_id,effective_from)
- UNIQUE(id,owner_user_id) [composite ownership target]
- monthly_amount>=0; effective_to>=effective_from; goal/account currencies match or explicit scenario FX assumption required
- No claim that scheduled contributions were executed; not bank transactions
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- monthly_amount: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(goal_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(account_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_tax_profile

Physical name: `public.customer_tax_profile`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

User-specific year/account/ownership tax facts; no embedded claim of current tax law.

Justification/source: Audit F06,F31; original separation assumptions/rules.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `tax_year` | `smallint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `filing_status` | `varchar(50)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `jurisdiction_geography_id` | `bigint` | YES | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `account_and_ownership_facts` | `jsonb` | NO | '{}'::jsonb |  | Self-reported facts only, max 64 KiB; no credentials. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `as_of` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_tax_profile` rows through this FK. Children are optional until created, even for required FKs.
- `jurisdiction_geography_id`: child references 0..1 `market_data_geography`; one parent has 0..many `customer_tax_profile` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(owner_user_id,tax_year)
- UNIQUE(id,owner_user_id) [composite ownership target]
- tax_year between 1900 and 9999; no formula or current-rule inference from tax facts
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(jurisdiction_geography_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## market_data_acquisition_event

Physical name: `public.market_data_acquisition_event`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Receipt-level acquisition lineage, separate from byte-deduplicated DataArtifact and importer attempts.

Justification/source: D1 provenance.json receipts/retrievals; requirement acquisition history.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `dataset_id` | `bigint` | NO | NONE | FK -> public.market_data_marketdataset.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `artifact_id` | `bigint` | NO | NONE | FK -> public.market_data_dataartifact.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `receipt_artifact_id` | `bigint` | YES | NONE | FK -> public.market_data_dataartifact.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `event_fingerprint` | `char(64)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `acquired_at` | `timestamptz` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `recorded_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `locally_documented_url` | `varchar(2048)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `origin` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_version_label` | `varchar(255)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `receipt_metadata` | `jsonb` | NO | '{}'::jsonb |  | Sanitized receipt subset, max 16 KiB; originals remain artifacts. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |

### Relationships and cardinalities

- `dataset_id`: child references exactly 1 `market_data_marketdataset`; one parent has 0..many `market_data_acquisition_event` rows through this FK. Children are optional until created, even for required FKs.
- `artifact_id`: child references exactly 1 `market_data_dataartifact`; one parent has 0..many `market_data_acquisition_event` rows through this FK. Children are optional until created, even for required FKs.
- `receipt_artifact_id`: child references 0..1 `market_data_dataartifact`; one parent has 0..many `market_data_acquisition_event` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(dataset_id,event_fingerprint)
- event_fingerprint lowercase 64 hex; source/acquisition date NULL if not evidenced
- No fake successful acquisition for 0-byte/failed assets; outcome preserved in receipt metadata; source may already exist in supplied archive
- Index: B-tree(dataset_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(artifact_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(receipt_artifact_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_spatial_layer

Physical name: `public.market_data_spatial_layer`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

One immutable source layer per selected dataset release, not a unique-property population.

Justification/source: 32 D2 GeoPackages; contracts/spatial/v1/dataset.schema.json.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `artifact_id` | `bigint` | NO | NONE | FK -> public.market_data_dataartifact.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_id` | `varchar(160)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `layer_name` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `layer_kind` | `varchar(30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `native_srid` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `geometry_mode` | `varchar(80)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_vintage_label` | `varchar(255)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `feature_count` | `bigint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_identifier_kind` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `descriptor` | `jsonb` | NO | '{}'::jsonb |  | Original fields/counts, curve/linearization and QA metadata; max 128 KiB or artifact pointer. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |

### Relationships and cardinalities

- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_spatial_layer` rows through this FK. Children are optional until created, even for required FKs.
- `artifact_id`: child references exactly 1 `market_data_dataartifact`; one parent has 0..many `market_data_spatial_layer` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(release_id,source_id,layer_name)
- UNIQUE(id,native_srid) [spatial feature CRS guard]
- layer_kind IN('parcel_basic','parcel_lir','address','tax_area','boundary'); native_srid IN(3857,26912,4326) only when declared by source
- feature_count>=0; release dataset.payload_kind spatial/reference; feature count and source ID set must reconcile before finalization
- Index: B-tree(release_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(artifact_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_spatial_feature

Physical name: `public.market_data_spatial_feature`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Source-snapshot feature with native geometry and attributes; not a stable economic property.

Justification/source: D2ns_record_id/ns_source_oid/source fields/flags; preserve invalid geometry.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `layer_id` | `bigint` | NO | NONE | FK -> public.market_data_spatial_layer.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_record_id` | `varchar(255)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_oid` | `varchar(160)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `native_srid` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `native_geom` | `geometry(Geometry)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `analysis_geom` | `geometry(Geometry,26912)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `county_fips` | `varchar(5)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_vintage` | `varchar(255)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `geometry_missing` | `boolean` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `geometry_valid` | `boolean` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `county_boundary_checked` | `boolean` | NO | false |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `outside_source_county` | `boolean` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `crosses_county_boundary` | `boolean` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `display_candidate` | `boolean` | NO | false |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_eligible` | `boolean` | NO | false |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `native_attributes` | `jsonb` | NO | '{}'::jsonb |  | Original native attributes retained losslessly, including PARCEL_ID/TAX_DISTRICT/TOTAL_MKT_VALUE; max 128 KiB or reviewed higher bound. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `quality_details` | `jsonb` | NO | '{}'::jsonb |  | Source QA interpretation, no eligibility inference; max 32 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |

### Relationships and cardinalities

- `layer_id`: child references exactly 1 `market_data_spatial_layer`; one parent has 0..many `market_data_spatial_feature` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(layer_id,native_srid) -> market_data_spatial_layer(id,native_srid)`: NO ACTION; source layer CRS immutable. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(layer_id,source_record_id)
- Composite FK(layer_id,native_srid)->spatial_layer(id,native_srid); ST_SRID(native_geom)=native_srid when nonnull
- Preserve source null/empty/invalid geometries: do NOT require ST_IsValid(native_geom) for storage; actual validity flags independently checked
- analysis_geom optional derived projected representation: ST_SRID26912 and transform lineage required; never ST_MakeValid implicitly; financial use blocked when invalid/uncertain
- property_eligible=false for D2; county FIPS 5 digit/source namespace distinct from county ordinal; business parcel IDs NOT globally unique
- Index: GiST(analysis_geom) WHERE analysis_geom IS NOT NULL AND geometry_valid=true
- Index: B-tree(layer_id,source_oid)
- Index: B-tree(county_fips)
- Index: GIN(native_attributes) only for selected measured access, not unconditional large JSON indexes
- Index: B-tree(layer_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_geography_feature

Physical name: `public.market_data_geography_feature`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Versioned many-to-many link from source geography to documented boundary feature components.

Justification/source: Historical county/municipal/approx ZIP Geo JSON; D2 reference metadata.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `geography_id` | `bigint` | NO | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `feature_id` | `bigint` | NO | NONE | FK -> public.market_data_spatial_feature.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `mapping_method` | `varchar(60)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `review_state` | `varchar(20)` | NO | 'candidate' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_artifact_id` | `bigint` | NO | NONE | FK -> public.market_data_dataartifact.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `geography_id`: child references exactly 1 `market_data_geography`; one parent has 0..many `market_data_geography_feature` rows through this FK. Children are optional until created, even for required FKs.
- `feature_id`: child references exactly 1 `market_data_spatial_feature`; one parent has 0..many `market_data_geography_feature` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_artifact_id`: child references exactly 1 `market_data_dataartifact`; one parent has 0..many `market_data_geography_feature` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(geography_id,feature_id)
- review_state IN('candidate','reviewed','rejected'); reviewed requires reliable source identifiers, same boundary vintage and evidence
- Do not equate Zillow Region ID, Census place, municipal FIPS, postal ZIP and ZCTA based on label; many source components may form one boundary
- Index: B-tree(geography_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(feature_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_artifact_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_geography_relation

Physical name: `public.market_data_geography_relation`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Explicit reviewed or candidate cross-namespace/overlapping geography mappings; no universal parent_id.

Justification/source: Geographic identity rules; boundaries can overlap/change.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `from_geography_id` | `bigint` | NO | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `to_geography_id` | `bigint` | NO | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `relation_kind` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `method_code` | `varchar(80)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `review_state` | `varchar(20)` | NO | 'candidate' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_from` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_to` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_artifact_id` | `bigint` | NO | NONE | FK -> public.market_data_dataartifact.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `limitations` | `jsonb` | NO | '{}'::jsonb |  | Precision/vintage evidence, max 16 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |

### Relationships and cardinalities

- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_geography_relation` rows through this FK. Children are optional until created, even for required FKs.
- `from_geography_id`: child references exactly 1 `market_data_geography`; one parent has 0..many `market_data_geography_relation` rows through this FK. Children are optional until created, even for required FKs.
- `to_geography_id`: child references exactly 1 `market_data_geography`; one parent has 0..many `market_data_geography_relation` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_artifact_id`: child references exactly 1 `market_data_dataartifact`; one parent has 0..many `market_data_geography_relation` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(release_id,from_geography_id,to_geography_id,relation_kind,method_code)
- from_geography_id<>to_geography_id; effective order; valid native identities; relation may overlap not contain
- No name-based inferred FKs; no customer-eligibility implication; geo metric overlap fraction is not household allocation
- Index: B-tree(release_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(from_geography_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(to_geography_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_artifact_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_coverage_policy

Physical name: `public.market_data_coverage_policy`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Versioned customer-display/coverage policy with immutable evidence.

Justification/source: Four full counties plus approved northern Utah County through Provo; contracts/spatial/v1.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `code` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `version` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_from` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_to` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `description` | `text` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_coverage_policy` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(code,version)
- No automatic whole Utah County/Logan expansion; effective bounds known only when documented
- Index: B-tree(release_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_coverage_rule

Physical name: `public.market_data_coverage_rule`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Distinct display approval, boundary review and exact property-eligibility status per policy/geography.

Justification/source: D2metadata/geography.json; approved municipalities/ZIP candidates.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `policy_id` | `bigint` | NO | NONE | FK -> public.market_data_coverage_policy.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `geography_id` | `bigint` | NO | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `display_allowed` | `boolean` | NO | false |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `requires_boundary_review` | `boolean` | NO | true |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_eligibility_state` | `varchar(20)` | NO | 'not_assessed' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_flags` | `jsonb` | NO | '{}'::jsonb |  | Retain historical vs current allowlist semantics, max 16 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |

### Relationships and cardinalities

- `policy_id`: child references exactly 1 `market_data_coverage_policy`; one parent has 0..many `market_data_coverage_rule` rows through this FK. Children are optional until created, even for required FKs.
- `geography_id`: child references exactly 1 `market_data_geography`; one parent has 0..many `market_data_coverage_rule` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(policy_id,geography_id)
- property_eligibility_state IN('not_assessed','review_required','excluded'); no approval state from these reference files
- 69 municipal current display rows may retain 13 review flags; postal ZIP not ZCTA; display_allowed never certifies every address
- Index: B-tree(policy_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(geography_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_address_parcel_match

Physical name: `public.market_data_address_parcel_match`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

One recorded confidence outcome per address and relation release.

Justification/source: D2relations/address_parcel_matches.csv1056977 rows.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `address_feature_id` | `bigint` | NO | NONE | FK -> public.market_data_spatial_feature.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `literal_source_parcel_identifier` | `varchar(255)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `classification` | `varchar(50)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_specific_use_approved` | `boolean` | NO | false |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_address_parcel_match` rows through this FK. Children are optional until created, even for required FKs.
- `address_feature_id`: child references exactly 1 `market_data_spatial_feature`; one parent has 0..many `market_data_address_parcel_match` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(release_id,address_feature_id)
- classification IN('VERIFIED_IDENTIFIER_MATCH','UNIQUE_SPATIAL_CANDIDATE','AMBIGUOUS_MATCH','CONFLICTING_INFORMATION','UNMATCHED')
- Feature must be address kind; candidates same county and selected snapshot; relation manifest pins referenced layer releases, not same numerical dataset
- property_specific_use_approved=false; no ownership/residency/tax certification
- Index: B-tree(release_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(address_feature_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_address_parcel_candidate

Physical name: `public.market_data_address_parcel_candidate`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Exploded JSON-array candidate edges; preserve all alternatives without selecting ownership.

Justification/source: spatial_candidate_record_ids_json in D2 address relation.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `match_id` | `bigint` | NO | NONE | FK -> public.market_data_address_parcel_match.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `parcel_feature_id` | `bigint` | NO | NONE | FK -> public.market_data_spatial_feature.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `position` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `match_id`: child references exactly 1 `market_data_address_parcel_match`; one parent has 0..many `market_data_address_parcel_candidate` rows through this FK. Children are optional until created, even for required FKs.
- `parcel_feature_id`: child references exactly 1 `market_data_spatial_feature`; one parent has 0..many `market_data_address_parcel_candidate` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(match_id,parcel_feature_id)
- UNIQUE(match_id,position)
- position>=0; parcel_feature layer_kind parcel_lir; namespaces/county/source snapshots verified; empty array means zero edge rows
- Index: B-tree(match_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(parcel_feature_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_parcel_tax_group

Physical name: `public.market_data_parcel_tax_group`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Grouped district/vintage review result with represented parcel count, not per-property tax bill.

Justification/source: D2relations/parcel_tax_candidates.csv1009 groups/1275235 represented features.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `parcel_layer_id` | `bigint` | NO | NONE | FK -> public.market_data_spatial_layer.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `county_fips` | `varchar(5)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `county_ordinal` | `varchar(2)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `tax_district_source` | `varchar(255)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_asof_vintage` | `varchar(255)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `rate_year` | `smallint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `classification` | `varchar(50)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `represented_feature_count` | `bigint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `assessment_year_verified` | `boolean` | NO | false |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_specific_use_approved` | `boolean` | NO | false |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_parcel_tax_group` rows through this FK. Children are optional until created, even for required FKs.
- `parcel_layer_id`: child references exactly 1 `market_data_spatial_layer`; one parent has 0..many `market_data_parcel_tax_group` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE NULL S NOT DISTINCT(release_id,parcel_layer_id,tax_district_source,source_asof_vintage,rate_year) [P G16]
- represented_feature_count>=0; original classification vocabulary retained (EXACT_IDENTIFIER/NORMALIZED_REVIEW_CANDIDATE/UNMATCHED; future EXTENSION classes only if source present)
- county ordinal distinct from FIPS; source ASOF not assessment year; D2 verified/approval flags=false; do not expand groups into 1275235 certified relationships
- Index: B-tree(release_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(parcel_layer_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_parcel_tax_candidate_key

Physical name: `public.market_data_parcel_tax_candidate_key`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Exploded native tax-key candidates linked only by verified tax-year/county/area/extension identity.

Justification/source: candidate_tax_area_keys_json; no automatic polygon/taxable-value linkage.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `group_id` | `bigint` | NO | NONE | FK -> public.market_data_parcel_tax_group.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `tax_area_geography_id` | `bigint` | NO | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `position` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `group_id`: child references exactly 1 `market_data_parcel_tax_group`; one parent has 0..many `market_data_parcel_tax_candidate_key` rows through this FK. Children are optional until created, even for required FKs.
- `tax_area_geography_id`: child references exactly 1 `market_data_geography`; one parent has 0..many `market_data_parcel_tax_candidate_key` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(group_id,tax_area_geography_id)
- UNIQUE(group_id,position)
- position>=0; geography namespaceutah_tax_area and year matches group.rate_year; original county Ordinal:area:extension preserved
- Not FK to tax polygon:1705 geometry features differ from 1726 rate keys; property financial-use unresolved
- Index: B-tree(group_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(tax_area_geography_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_zip_county_crosswalk

Physical name: `public.market_data_zip_county_crosswalk`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Direction-specific postal ZIP/county allocation ratios with native source period.

Justification/source: D2zip_to_county.csv andcounty_to_zip.csv359 pairs each; HUD2026 Q 2.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `postal_zip_geography_id` | `bigint` | NO | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `county_geography_id` | `bigint` | NO | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `direction` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_year` | `smallint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_quarter` | `smallint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `ratio_origin_code` | `varchar(5)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `res_ratio` | `numeric(38,30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `bus_ratio` | `numeric(38,30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `oth_ratio` | `numeric(38,30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `tot_ratio` | `numeric(38,30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_specific_use_approved` | `boolean` | NO | false |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_zip_county_crosswalk` rows through this FK. Children are optional until created, even for required FKs.
- `postal_zip_geography_id`: child references exactly 1 `market_data_geography`; one parent has 0..many `market_data_zip_county_crosswalk` rows through this FK. Children are optional until created, even for required FKs.
- `county_geography_id`: child references exactly 1 `market_data_geography`; one parent has 0..many `market_data_zip_county_crosswalk` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(release_id,direction,postal_zip_geography_id,county_geography_id,source_year,source_quarter)
- direction IN('zip_to_county','county_to_zip'); quarter 1-4; all ratios[0,1]; residential zero valid
- Origin code matches direction; namespaces postal ZIP and county; no FK joins to Census ZCTA; origin total sums tolerance 0.000001 verified at release validation
- Reject input needing>30 fractional digits without reviewed wider type; do not round exact source ratios
- res_ratio: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- bus_ratio: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- oth_ratio: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- tot_ratio: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(release_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(postal_zip_geography_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(county_geography_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_tax_nomenclature

Physical name: `public.market_data_tax_nomenclature`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Retained duplicate-native-key descriptions/page evidence without certifying applicability.

Justification/source: D2relations/tax_nomenclature.csv1704 rows; original 124-page PDF.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `tax_area_geography_id` | `bigint` | NO | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_row_number` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `tax_year` | `smallint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `nomenclature` | `text` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_page` | `smallint` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `market_data_tax_nomenclature` rows through this FK. Children are optional until created, even for required FKs.
- `tax_area_geography_id`: child references exactly 1 `market_data_geography`; one parent has 0..many `market_data_tax_nomenclature` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(release_id,source_row_number)
- source_row_number>=1; source_page>=1; preserve repeated native tax keys by physical source-row identity
- Geography must match native county ordinal/area/extension/year. Full CSV remains authoritative artifact.
- Index: B-tree(release_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(tax_area_geography_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_housing_segment

Physical name: `public.market_data_housing_segment`. Owner: **market_data**. State: `PROPOSED`. Data class: `public_reference_or_spatial`.

Typed query projection of a source series segment; cannot create segmentation absent from source.

Justification/source: Zillow mixed segments; HUD bedroom 0-4; ACS gross rent; measurement distinctions.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `series_id` | `bigint` | NO | NONE | PK / FK -> public.market_data_marketseries.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_type_code` | `varchar(60)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `bedroom_definition` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `bedrooms_min` | `smallint` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `bedrooms_max` | `smallint` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `rent_measurement` | `varchar(30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `utilities_included` | `boolean` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `publisher_segment_label` | `text` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `projection_version` | `varchar(80)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `series_id`: child references exactly 1 `market_data_marketseries`; one parent has at most 1 `market_data_housing_segment` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.
- bedroom_definition IN('unsegmented','exact','range','open_ended','unreported'); unsegmented/unreported=>both NULL; exact=>min=max>=0; range=>0<=min<=max; open_ended=>min>=0,max NULL
- rent_measurement IN('not_applicable','asking','executed','gross_survey','gross_policy','typical_market','index','unknown'); source explicit only
- HUDbedrooms_4means exact 4, never 4+; Zillow mixed segment has no exact bedroom or separate apartment/detached type; utilities unknown NULL; financial eligibility remains separate

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_instrument

Physical name: `public.market_data_instrument`. Owner: **market_data**. State: `PROPOSED_DEFERRED`. Data class: `public_reference_or_spatial`.

Source-identified investment/cash/security reference; no fabricated prices or recommendations.

Justification/source: Audit F04-F06,F25-F27 future research; chosen product identity/currency.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `namespace` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `external_code` | `varchar(160)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(255)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `asset_class` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `quote_currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `source_dataset_id` | `bigint` | YES | NONE | FK -> public.market_data_marketdataset.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `definition` | `jsonb` | NO | '{}'::jsonb |  | Shareclass/venue/corporate-action/contract identifiers and source limits; max 32 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |

### Relationships and cardinalities

- `source_dataset_id`: child references 0..1 `market_data_marketdataset`; one parent has 0..many `market_data_instrument` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(namespace,external_code)
- asset_class constrained to documented cash/deposit/bond/equity_fund/equity/REIT/commodity/crypto/derivative/private_product; user-selected products only
- Ticker name alone not global identity; no automatic recommendation/predicted price. No suitable total-return dataset currently held.
- Index: B-tree(source_dataset_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## market_data_instrument_series

Physical name: `public.market_data_instrument_series`. Owner: **market_data**. State: `PROPOSED_DEFERRED`. Data class: `public_reference_or_spatial`.

Explicit instrument-to-existing series attachment and return-definition metadata.

Justification/source: Price-vs-total-return/yield/distribution distinctions; future verified assets only.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `series_id` | `bigint` | NO | NONE | PK / FK -> public.market_data_marketseries.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `instrument_id` | `bigint` | NO | NONE | FK -> public.market_data_instrument.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `return_basis` | `varchar(30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `distribution_treatment` | `varchar(80)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `price_adjustment` | `varchar(80)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `calendar_code` | `varchar(80)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `series_id`: child references exactly 1 `market_data_marketseries`; one parent has at most 1 `market_data_instrument_series` rows through this FK. Children are optional until created, even for required FKs.
- `instrument_id`: child references exactly 1 `market_data_instrument`; one parent has 0..many `market_data_instrument_series` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.
- return_basis IN('price_level','price_return','total_return_index','total_return','yield','distribution'); match MarketMetric unit/definition exactly
- Total return requires documented reinvestment/corporate-actions; borrowing PMMS,CPI,ZHVI and FHFA cannot be tagged as investment return
- Series geography must be genuinely source-documented nation/global context; no invented location. New product policies/contracts needed.
- Index: B-tree(instrument_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Public versioned reference; retain cited source/release evidence; finalized release children immutable and PROTECT; cannot silently edit source snapshots.

## customer_position

Physical name: `public.customer_position`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Dated holdings within an owner account; no portfolio recommendation engine.

Justification/source: Private balances/holdings; audit F05,F06,F25,F26.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `account_id` | `bigint` | NO | NONE | FK -> public.customer_financial_account.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `instrument_id` | `bigint` | NO | NONE | FK -> public.market_data_instrument.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `as_of` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `quantity` | `numeric(34,18)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `cost_basis` | `numeric(24,8)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_position` rows through this FK. Children are optional until created, even for required FKs.
- `account_id`: child references exactly 1 `customer_financial_account`; one parent has 0..many `customer_position` rows through this FK. Children are optional until created, even for required FKs.
- `instrument_id`: child references exactly 1 `market_data_instrument`; one parent has 0..many `customer_position` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `customer_position` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(account_id,owner_user_id) -> customer_financial_account(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(evidence_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(account_id,instrument_id,as_of)
- UNIQUE(id,owner_user_id) [composite ownership target]
- Quantity signed only if explicit short-position support approved; initial scope quantity>=0; cost_basis>=0 or NULL
- Position valuation derived from a pinned actual quote/history; never populate missing price with 0; account instrument currency mismatch requires explicit FX assumption.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- quantity: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- cost_basis: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(account_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(instrument_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_document_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_product_quote

Physical name: `public.customer_product_quote`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Actual dated user-supplied deposit/investment/financing product terms; not a public benchmark.

Justification/source: Audit F02-F04,F11; exact quotes can replace public yields for named forward cases.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `instrument_id` | `bigint` | YES | NONE | FK -> public.market_data_instrument.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `product_label` | `varchar(255)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `quoted_on` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `valid_until` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `rate_percent` | `numeric(16,8)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `rate_convention` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `matures_on` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `fees_and_liquidity` | `jsonb` | NO | '{}'::jsonb |  | Known quote-specific fees, early withdrawal, lockup and compounding terms; typed per version; max 32 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `evidence_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `quote_kind` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `loan_principal` | `numeric(24,8)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `loan_term_months` | `integer` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `points_percent` | `numeric(16,8)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `contract_terms` | `jsonb` | NO | '{}'::jsonb | | PROPOSED_DEFERRED typed product/contract-specific payoff, capital calls, collateral, lockup and fees; no private facts in public instrument definition; max 64 KiB, no secrets. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_product_quote` rows through this FK. Children are optional until created, even for required FKs.
- `instrument_id`: child references 0..1 `market_data_instrument`; one parent has 0..many `customer_product_quote` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `customer_product_quote` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(evidence_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- Rate convention explicit APR/APY/effective_rate/price_only/not_provided; rate NULL iff quote does not provide rate
- valid_until>=quoted_on; currency+term/maturity documented; no historical series claimed from a quote
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- rate_percent: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- quote_kind IN('deposit','loan','security'); loan_principal/loan_term_months/points apply only to loan; principal>=0,term>0,points>=0 when present
- rate_convention APR/APY/effective_rate/quoted_yield/price_only/not_provided; proposed numeric rate is percent, not fraction; original quote retained
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(instrument_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_document_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_property

Physical name: `public.customer_property`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Private user subject/comparable property, including manually supplied out-of-state location.

Justification/source: PDF rent/buy; audit F08-F24; no reliable stable public property identity.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `label` | `varchar(150)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `address_text` | `varchar(500)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `country_code` | `char(2)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_type_code` | `varchar(60)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `bedroom_definition` | `varchar(20)` | NO | 'unreported' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `bedrooms_min` | `smallint` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `bedrooms_max` | `smallint` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `floor_area_sqft` | `numeric(18,4)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `use_context` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `created_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_property` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- Bedroom exact/range/open_ended/unreported rules as housing_segment; floor_area_sqft>0 or NULL
- Property type apartment/condo/townhouse/detached/duplex/triplex/fourplex/room/ADU/commercial/parking/storage/land/unknown; no inferred type from regional statistic
- use_context owner_residence/comparable/rental/other_documented; address self-reported, not publicly certified
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- floor_area_sqft: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_property_unit

Physical name: `public.customer_property_unit`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Individual room/ADU/rental unit within a user subject property, not a parcel subdivision.

Justification/source: Audit F13-F15,F18,F23 unit/bedroom-specific rental requirements.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_id` | `bigint` | NO | NONE | FK -> public.customer_property.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `unit_label` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `unit_type` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `bedrooms` | `smallint` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `floor_area_sqft` | `numeric(18,4)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `utility_allocation_basis` | `varchar(80)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_property_unit` rows through this FK. Children are optional until created, even for required FKs.
- `property_id`: child references exactly 1 `customer_property`; one parent has 0..many `customer_property_unit` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(property_id,owner_user_id) -> customer_property(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(property_id,unit_label)
- UNIQUE(id,property_id,owner_user_id)
- UNIQUE(id,owner_user_id) [composite ownership target]
- bedrooms>=0 or NULL; floor_area_sqft>0 or NULL; unit_type room/ADU/apartment/other_documented
- A spare room is not automatically equivalent to a studio; does not establish permit/ownership.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- floor_area_sqft: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(property_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_property_reference

Physical name: `public.customer_property_reference`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Reviewed or candidate private-property/public-feature bridge; never inferred by shared labels.

Justification/source: D2 uncertain address/parcel relationships and exact private property use.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_id` | `bigint` | NO | NONE | FK -> public.customer_property.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `feature_id` | `bigint` | NO | NONE | FK -> public.market_data_spatial_feature.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `match_method` | `varchar(80)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `review_state` | `varchar(20)` | NO | 'candidate' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `reviewed_at` | `timestamptz` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_property_reference` rows through this FK. Children are optional until created, even for required FKs.
- `property_id`: child references exactly 1 `customer_property`; one parent has 0..many `customer_property_reference` rows through this FK. Children are optional until created, even for required FKs.
- `feature_id`: child references exactly 1 `market_data_spatial_feature`; one parent has 0..many `customer_property_reference` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `customer_property_reference` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(property_id,owner_user_id) -> customer_property(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(evidence_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(property_id,feature_id,match_method)
- UNIQUE(id,owner_user_id) [composite ownership target]
- review_state IN('candidate','reviewed','rejected'); reviewed requires actual reviewed evidence and date
- No automatic financial tax/ownership/eligibility flag; public record source namespace/vintage retained
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(property_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(feature_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_document_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_property_quote

Physical name: `public.customer_property_quote`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Actual purchase/rent/room/ADU/unit quote or executed contract amount with date and definition.

Justification/source: Comparable rent absence; exact user quotes required for named property decisions.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_id` | `bigint` | NO | NONE | FK -> public.customer_property.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `unit_id` | `bigint` | YES | NONE | FK -> public.customer_property_unit.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `quote_kind` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `amount` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `amount_period` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `quoted_on` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_from` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_to` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `rent_definition` | `varchar(30)` | NO | 'not_applicable' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `utilities_included` | `boolean` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `furnished` | `boolean` | YES | NONE | | Quoted furnishing inclusion only if documented; NULL unknown, not assumedunfurnished. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_property_quote` rows through this FK. Children are optional until created, even for required FKs.
- `property_id`: child references exactly 1 `customer_property`; one parent has 0..many `customer_property_quote` rows through this FK. Children are optional until created, even for required FKs.
- `unit_id`: child references 0..1 `customer_property_unit`; one parent has 0..many `customer_property_quote` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `customer_property_quote` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(property_id,owner_user_id) -> customer_property(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(unit_id,owner_user_id) -> customer_property_unit(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(evidence_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(unit_id,property_id,owner_user_id) -> customer_property_unit(id,property_id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; when unit_idNULL match SIMPLE permits whole-property input. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- amount>=0; quote_kind purchase_offer/listing_price/listing_rent/executed_rent/room_rent/ADU_rent/unit_rent; amount_period one_off/month/night as explicit source
- Unit belongs to property+same owner via composite FK(unit_id,property_id,owner_user_id); nullable unit means whole property
- Rent definition asking/executed/gross/user_quote/not_applicable; unknown utilities NULL; exact property/bedrooms from quoted unit/property frozen in scenario, not claimed regional comparable
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- amount: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(property_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(unit_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_document_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_property_cost

Physical name: `public.customer_property_cost`. Owner: **customer**. State: `PROPOSED`. Data class: `private_user`.

Itemized tax/insurance/HOA/maintenance/capex/utilities/transaction/operating cost evidence or editable assumption.

Justification/source: PDF pp 8-9; audit ownership costs and F13-F24 operations.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `property_id` | `bigint` | NO | NONE | FK -> public.customer_property.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `unit_id` | `bigint` | YES | NONE | FK -> public.customer_property_unit.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `cost_code` | `varchar(50)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `amount` | `numeric(24,8)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `rate_percent` | `numeric(16,8)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `rate_base` | `varchar(50)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `cadence` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `as_of` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_from` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_to` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `input_origin` | `varchar(30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `tax_year` | `smallint` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `assessment_year` | `smallint` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `taxable_value` | `numeric(24,8)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `terms` | `jsonb` | NO | '{}'::jsonb |  | Evidence of deductible/coverage/exemptions/assessment/insurance use restrictions; max 32 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `evidence_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_property_cost` rows through this FK. Children are optional until created, even for required FKs.
- `property_id`: child references exactly 1 `customer_property`; one parent has 0..many `customer_property_cost` rows through this FK. Children are optional until created, even for required FKs.
- `unit_id`: child references 0..1 `customer_property_unit`; one parent has 0..many `customer_property_cost` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `customer_property_cost` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(property_id,owner_user_id) -> customer_property(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(unit_id,owner_user_id) -> customer_property_unit(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(evidence_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(unit_id,property_id,owner_user_id) -> customer_property_unit(id,property_id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; when unit_idNULL match SIMPLE permits whole-property input. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- Exactly one of amount/rate_percent non NULL; values>=0; percent rate requires explicit base; known source percent 0 canbe valid
- Same unit/property/owner composite guard; tax_year/assessment_year/taxable_value only taxcost; source_asof never assumed assessment year
- Origin actual_quote/actual_bill/user_input/editable_assumption; no legal-rule inference; vacancy/shock parameters live in scenario assumptions, not falsely observed costs
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- amount: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- rate_percent: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- taxable_value: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(property_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(unit_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_document_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_business_case

Physical name: `public.customer_business_case`. Owner: **customer**. State: `PROPOSED_DEFERRED`. Data class: `private_user`.

Deferred private named-business/product deal facts, no representative return benchmark.

Justification/source: Audit F28 business/franchise/vending/laundromat/equipment/vehicle cases.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(150)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `business_kind` | `varchar(60)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `purchase_price` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `working_capital` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_hours_per_month` | `numeric(12,4)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `contract_terms` | `jsonb` | NO | '{}'::jsonb |  | Actual deal-specific capital/lease/permission/exit/lockup terms; max 64 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `evidence_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_business_case` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `customer_business_case` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(evidence_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- purchase_price>=0; working_capital>=0; owner_hours_per_month>=0 or NULL
- Do not fabricate representative public business returns; verified actual deal records required.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- purchase_price: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- working_capital: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- owner_hours_per_month: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_document_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## customer_business_cashflow

Physical name: `public.customer_business_cashflow`. Owner: **customer**. State: `PROPOSED_DEFERRED`. Data class: `private_user`.

Dated actual/user-documented business revenue/expense/capex lines, separate from scenario results.

Justification/source: Audit F28 requires verifiable historical deal financial records.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `business_case_id` | `bigint` | NO | NONE | FK -> public.customer_business_case.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `period_start` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `period_end` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `line_code` | `varchar(80)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `flow_kind` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `amount` | `numeric(24,8)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_state` | `varchar(30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM SET NULL | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `customer_business_cashflow` rows through this FK. Children are optional until created, even for required FKs.
- `business_case_id`: child references exactly 1 `customer_business_case`; one parent has 0..many `customer_business_cashflow` rows through this FK. Children are optional until created, even for required FKs.
- `evidence_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `customer_business_cashflow` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(business_case_id,owner_user_id) -> customer_business_case(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(evidence_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(business_case_id,period_start,period_end,line_code,flow_kind)
- UNIQUE(id,owner_user_id) [composite ownership target]
- period_end>=period_start; amount>=0; flow_kind IN('revenue','operating_expense','capex','financing','tax','exit')
- Currency inherited from business; evidence_state supplied/unverified/reviewed; no event probability or average-return inference
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- amount: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(business_case_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(evidence_document_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## simulation_scenario

Physical name: `public.simulation_scenario`. Owner: **simulation**. State: `PROPOSED`. Data class: `private_simulation_result`.

Owner saved/copyable decision container; real profile never mutated by simulation.

Justification/source: PDFpp 2-4; audit 32 scenario IDs with deferred tiers.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(150)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `scenario_type` | `varchar(12)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `state` | `varchar(20)` | NO | 'draft' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `created_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `updated_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `simulation_scenario` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- scenario_type F01-F32 catalog keys; state IN('draft','saved','archived'); tier enablement separate from physical schema support
- Copying creates a new scenario/revision with source revision hash recorded in provenance; no parent pointer required for reproduction
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## simulation_revision

Physical name: `public.simulation_revision`. Owner: **simulation**. State: `PROPOSED`. Data class: `private_simulation_result`.

Immutable versioned input snapshot: household/property/portfolio facts, assumptions and evidence origins frozen.

Justification/source: PDF same baseline/common horizon and no changes to profile; every scenario input row in audit.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `scenario_id` | `bigint` | NO | NONE | FK -> public.simulation_scenario.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `revision_number` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `as_of` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `horizon_months` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `base_currency` | `char(3)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `input_schema_version` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `input_sha256` | `char(64)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `household_snapshot` | `jsonb` | NO | '{}'::jsonb |  | Copied typed financial schedules, balances, loan terms, tax profile and goals; max 1 MiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `property_snapshot` | `jsonb` | NO | '{}'::jsonb |  | Chosen properties/units/quotes/costs incl exact location/type/bedroom/utility terms; max 1 MiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `investment_snapshot` | `jsonb` | NO | '{}'::jsonb |  | Chosen holdings, quoted products, fee/liquidity/currency/return conventions; max 1 MiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `assumptions` | `jsonb` | NO | '{}'::jsonb |  | Versioned names+value+unit+frequency+origin for future paths, vacancy/turn over/ownerhours/shocks; max 1 MiB; never observed. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `input_provenance` | `jsonb` | NO | '{}'::jsonb |  | Input JSON pointer -> origin user/proxy/observed/derived/assumption/rule; external references resolved by explicit snapshot data or market_input/rule_evidence; max 1 MiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `created_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `sealed_at` | `timestamptz` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `coverage_policy_id` | `bigint` | YES | NONE | FK -> public.market_data_coverage_policy.id; ORM PROTECT | Immutable exact policy version used; NULL when no policy decision consumed. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `simulation_revision` rows through this FK. Children are optional until created, even for required FKs.
- `scenario_id`: child references exactly 1 `simulation_scenario`; one parent has 0..many `simulation_revision` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(scenario_id,owner_user_id) -> simulation_scenario(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

- `coverage_policy_id`: child references 0..1coverage_policy; one policy has 0..many revisions; policyretainedforreplay.

### Uniqueness, checks and indexes

- UNIQUE(scenario_id,revision_number)
- UNIQUE(id,owner_user_id) [composite ownership target]
- revision_number>=1; horizon_months>0 with reviewed cap; SHA256 lowercase; JSON source schema and total 4 MiB size limits explicit
- Seal snapshot and all market/rule input associations atomically; prohibit up dates after sealed; edits/copies make new revision; all inputs currency/unit/compounding/origin known
- No credentials/private file blobs inside JSON; no invented observations/return histories/property eligibility
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(scenario_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private immutable after seal; owner erasure deletes revisions/results and private artifacts with audit-safe logging; public market data retained.

Pin coverage policy and interpreted flags in input_provenance whenever used; no live policy lookup on replay. Index: B-tree(coverage_policy_id).

## simulation_market_input

Physical name: `public.simulation_market_input`. Owner: **simulation**. State: `PROPOSED`. Data class: `private_simulation_result`.

Pin exact immutable release+series/date selector used by one snapshot input.

Justification/source: ExistingMarketSeriesResultrelease_id and public observed vs assumptions separation.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `revision_id` | `bigint` | NO | NONE | FK -> public.simulation_revision.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `input_key` | `varchar(160)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `release_id` | `bigint` | NO | NONE | FK -> public.market_data_datasetrelease.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `series_id` | `bigint` | NO | NONE | FK -> public.market_data_marketseries.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `start_on` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `end_on` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `selection_version` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `resolution_role` | `varchar(30)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `missing_period_policy` | `varchar(40)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `simulation_market_input` rows through this FK. Children are optional until created, even for required FKs.
- `revision_id`: child references exactly 1 `simulation_revision`; one parent has 0..many `simulation_market_input` rows through this FK. Children are optional until created, even for required FKs.
- `release_id`: child references exactly 1 `market_data_datasetrelease`; one parent has 0..many `simulation_market_input` rows through this FK. Children are optional until created, even for required FKs.
- `series_id`: child references exactly 1 `market_data_marketseries`; one parent has 0..many `simulation_market_input` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(revision_id,owner_user_id) -> simulation_revision(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(revision_id,input_key)
- UNIQUE(id,owner_user_id) [composite ownership target]
- start_on<=end_on; same dataset for release/series enforced by new cross-row guard; release validated and accessible under reviewed scope/policy
- resolution_role exact_source_measurement/disclosed_aggregate_proxy; do not cross city/metro/type/bedroom definitions invisibly
- Missing period policy fail_or_unavailable/explicit_endpoint_pairs; no imputation default. Selector/period keys and source metadata frozen atseal; active publication pointer not queried on replay.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(revision_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(release_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(series_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## simulation_run

Physical name: `public.simulation_run`. Owner: **simulation**. State: `PROPOSED`. Data class: `private_simulation_result`.

Calculation attempt with engine/conventions/version/seed, not market import.

Justification/source: PDF saved/reproducible scenarios; optional deferred model versions.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `revision_id` | `bigint` | NO | NONE | FK -> public.simulation_revision.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `engine_version` | `varchar(160)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `engine_artifact_sha256` | `char(64)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `conventions_version` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `configuration_sha256` | `char(64)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `random_seed` | `bigint` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `status` | `varchar(20)` | NO | 'pending' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `started_at` | `timestamptz` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `finished_at` | `timestamptz` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `error_code` | `varchar(100)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `run_summary` | `jsonb` | NO | '{}'::jsonb |  | Sanitized validation/availability/warning counts, not debug dumps; max 64 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `simulation_run` rows through this FK. Children are optional until created, even for required FKs.
- `revision_id`: child references exactly 1 `simulation_revision`; one parent has 0..many `simulation_run` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(revision_id,owner_user_id) -> simulation_revision(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- status IN('pending','running','succeeded','partial','failed'); finished_at>=started_at; finished statuses requirefinished_at
- Revision must be sealed; engine hash/conventions/schema/config + pinned release selectors recorded; randomseed only meaningful for separately approved stochastic work
- Successful final run/result cells immutable; retries create newrun; no dynamic user baseline or publication reads on replay
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(revision_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## simulation_result

Physical name: `public.simulation_result`. Owner: **simulation**. State: `PROPOSED`. Data class: `private_simulation_result`.

Typed monthly/summary derived outcome cells, never original MarketObservation.

Justification/source: PDF net worth,cash,monthly flow,debt,equity,housingcost,goalprogress; deferred forecast targets.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `run_id` | `bigint` | NO | NONE | FK -> public.simulation_run.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `metric_code` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `subject_key` | `varchar(160)` | NO | 'household' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `period_index` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `reference_date` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `value` | `numeric(34,18)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `unit` | `varchar(80)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `currency` | `char(3)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `value_state` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `result_kind` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `details` | `jsonb` | NO | '{}'::jsonb |  | Bounded explanation/origin/confidence limitations; max 16 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `simulation_result` rows through this FK. Children are optional until created, even for required FKs.
- `run_id`: child references exactly 1 `simulation_run`; one parent has 0..many `simulation_result` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(run_id,owner_user_id) -> simulation_run(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(run_id,metric_code,subject_key,period_index)
- UNIQUE(id,owner_user_id) [composite ownership target]
- period_index>=0;0 explicit summary not fictitious month; positive indices map to revision horizon; summary date optional, period dates consistent
- value NULL iffstate unavailable/not_applicable; zero only actual derived 0; value_state available/unavailable/not_applicable
- result_kind derived/scenario/forecast; no observed label; calibrated probability/interval metrics forbidden until independently validated methodology/evaluation exists
- Moneyunitrequires currency; ratiometriccurrency NULL; comparison re spec ts net worth/liquidcash/principal-vs-expense distinctions
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- value: finite (reject NaN/Infinity), enforce declared scale before PostgreSQL cast; never implicit rounding.
- Index: B-tree(run_id,metric_code,period_index)
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(run_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## simulation_comparison

Physical name: `public.simulation_comparison`. Owner: **simulation**. State: `PROPOSED`. Data class: `private_simulation_result`.

Owner saved comparison of compatible run snapshots on common starting resources/time.

Justification/source: PDF compare/save/copy/revisit scenarios; F07-F12/F29-F30.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `name` | `varchar(150)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `created_at` | `timestamptz` | NO | now() |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `comparison_policy_version` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `compatibility_summary` | `jsonb` | NO | '{}'::jsonb |  | Recorded common currency/horizon/starting re source checks, differences and declared overrides; max 64 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `simulation_comparison` rows through this FK. Children are optional until created, even for required FKs.

### Uniqueness, checks and indexes

- UNIQUE(id,owner_user_id) [composite ownership target]
- A comparison is a container; cannot become presentation-complete until at least 2 eligible runs including exactly 1 baseline added.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

## simulation_comparison_item

Physical name: `public.simulation_comparison_item`. Owner: **simulation**. State: `PROPOSED`. Data class: `private_simulation_result`.

Many runs reused across comparisons without copying output cells.

Justification/source: PDF common-time line comparison.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `comparison_id` | `bigint` | NO | NONE | FK -> public.simulation_comparison.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `run_id` | `bigint` | NO | NONE | FK -> public.simulation_run.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `display_order` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `role` | `varchar(20)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `simulation_comparison_item` rows through this FK. Children are optional until created, even for required FKs.
- `comparison_id`: child references exactly 1 `simulation_comparison`; one parent has 0..many `simulation_comparison_item` rows through this FK. Children are optional until created, even for required FKs.
- `run_id`: child references exactly 1 `simulation_run`; one parent has 0..many `simulation_comparison_item` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(comparison_id,owner_user_id) -> simulation_comparison(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(run_id,owner_user_id) -> simulation_run(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(comparison_id,run_id)
- UNIQUE(comparison_id,display_order)
- UNIQUE(comparison_id) WHERE role='baseline'
- UNIQUE(id,owner_user_id) [composite ownership target]
- display_order>=0; role IN('baseline','alter native'); cross-private owner guards apply
- Completed/partial run availability explicitly accepted; basecurrency/asof/horizon/start re sources compatible or invalid comparison; exactly 1 baseline and>=2 items checked at comparison finalization
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(comparison_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(run_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private comparison link can be removed; referenced run retained while in use; owner erasure removes comparison links before runs.

## simulation_rule_evidence

Physical name: `public.simulation_rule_evidence`. Owner: **simulation**. State: `PROPOSED`. Data class: `private_simulation_result`.

Snapshot-specific authoritative/documented rules/permissions evidence and unresolved status.

Justification/source: Audit F13-F24,F31 legal/property eligibility and tax/account rules remain missing.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `id` | `bigint` | NO | GENERATED BY DEFAULT AS ID ENTITY | PK | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `revision_id` | `bigint` | NO | NONE | FK -> public.simulation_revision.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `rule_code` | `varchar(100)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `jurisdiction_geography_id` | `bigint` | YES | NONE | FK -> public.market_data_geography.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `jurisdiction_label` | `varchar(255)` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_from` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `effective_to` | `date` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `private_document_id` | `bigint` | YES | NONE | FK -> public.customer_evidence_document.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `public_artifact_id` | `bigint` | YES | NONE | FK -> public.market_data_dataartifact.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `review_state` | `varchar(25)` | NO | 'unknown' |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `reviewed_at` | `timestamptz` | YES | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evidence_summary` | `jsonb` | NO | '{}'::jsonb |  | Exact authority/citation/version/property-use/account-tax applicability and limitations; max 64 KiB; no invented legalconclusions. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `input_scope_key` | `varchar(160)` | NO | 'household' | | Stable key resolving to exactly one household/property subject in the sealed input snapshot; per-property rules are not merged. |

### Relationships and cardinalities

- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `simulation_rule_evidence` rows through this FK. Children are optional until created, even for required FKs.
- `revision_id`: child references exactly 1 `simulation_revision`; one parent has 0..many `simulation_rule_evidence` rows through this FK. Children are optional until created, even for required FKs.
- `jurisdiction_geography_id`: child references 0..1 `market_data_geography`; one parent has 0..many `simulation_rule_evidence` rows through this FK. Children are optional until created, even for required FKs.
- `private_document_id`: child references 0..1 `customer_evidence_document`; one parent has 0..many `simulation_rule_evidence` rows through this FK. Children are optional until created, even for required FKs.
- `public_artifact_id`: child references 0..1 `market_data_dataartifact`; one parent has 0..many `simulation_rule_evidence` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(revision_id,owner_user_id) -> simulation_revision(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.
- Additional composite FK `(private_document_id,owner_user_id) -> customer_evidence_document(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- UNIQUE(revision_id,input_scope_key,rule_code)
- UNIQUE(id,owner_user_id) [composite ownership target]
- review_state IN('unknown','source_documented','reviewed','blocked'); reviewed requires actual cited evidence and review date
- At most 1 private/public document FK; unknown may have none; effective order; private evidence owner guard; state reviewed is a recorded fact of review, not automatic legal certification
- D2 parcel tax matches/HUD FMR/absenceofrules cannot establish allowed use or tax eligibility; evidence frozenatseal.
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(revision_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(jurisdiction_geography_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(private_document_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(public_artifact_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.

Sealed rule evidence protects cited private documents. Owner erasure removes scenario/evidence links before deleting the documents and private files.

## simulation_forecast_evaluation

Physical name: `public.simulation_forecast_evaluation`. Owner: **simulation**. State: `PROPOSED_DEFERRED`. Data class: `private_simulation_result`.

Deferred walk-forward model/evaluation metadata attached to a pinned run, separate from observed series.

Justification/source: PDFpp 9-11 target,cutoff,model version,horizon,baseline/errors and intervalcalibration; F32.

| Column | PostgreSQL type | Nullable | Default | Key / reference | Meaning |
|---|---|---|---|---|---|
| `run_id` | `bigint` | NO | NONE | PK / FK -> public.simulation_run.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `owner_user_id` | `integer` | NO | NONE | FK -> public.auth_user.id; ORM CASCADE | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `target_series_id` | `bigint` | NO | NONE | FK -> public.market_data_marketseries.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `model_version` | `varchar(160)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `training_cutoff` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evaluation_start` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evaluation_end` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `forecast_origin` | `date` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `forecast_horizon_months` | `integer` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `baseline_version` | `varchar(160)` | NO | NONE |  | Typed field defined by the responsibility/constraints below; no invented observed value. |
| `evaluation_metrics` | `jsonb` | NO | '{}'::jsonb |  | Target/horizon-specific heldout errors/coverage/population and calibration status; max 128 KiB. JSON object; versioned schema, finite numbers, no secrets; explicit size bound. |
| `model_artifact_id` | `bigint` | YES | NONE | FK -> public.market_data_dataartifact.id; ORM PROTECT | Typed field defined by the responsibility/constraints below; no invented observed value. |

### Relationships and cardinalities

- `run_id`: child references exactly 1 `simulation_run`; one parent has at most 1 `simulation_forecast_evaluation` rows through this FK. Children are optional until created, even for required FKs.
- `owner_user_id`: child references exactly 1 `auth_user`; one parent has 0..many `simulation_forecast_evaluation` rows through this FK. Children are optional until created, even for required FKs.
- `target_series_id`: child references exactly 1 `market_data_marketseries`; one parent has 0..many `simulation_forecast_evaluation` rows through this FK. Children are optional until created, even for required FKs.
- `model_artifact_id`: child references 0..1 `market_data_dataartifact`; one parent has 0..many `simulation_forecast_evaluation` rows through this FK. Children are optional until created, even for required FKs.
- Additional composite FK `(run_id,owner_user_id) -> simulation_run(id,owner_user_id)`: NO ACTION DEFERRABLE INITIALLY DEFERRED; alongside explicit ORM deletion policy. Compatible types/target uniqueness are validated mechanically.

### Uniqueness, checks and indexes

- Primary-key uniqueness only unless framework source above specifies further migration constraints.
- training_cutoff<evaluation_start<=evaluation_end<=forecast_origin; horizon>0; source publication vintages and input releases pinned; unknown historical availability limits real-time back test claims
- No training/modelaccuracyexecutionnow; no individual-stockpredictionfeature; future ZORI/ZHVI aggregate forecast only when justified; low/high assumptions not statistical intervals
- Owner is server-bound auth user; immutable. Every FK to another private table has additional composite ownership guard (parent_id,owner_user_id) -> parent(id,owner_user_id), deferred NO ACTION; parent primary owner_user_id handled directly. No cross-user reassignment.
- Index: B-tree(owner_user_id)
- Index: B-tree(owner_user_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(target_series_id) [FK lookup; skip if covered by composite index prefix]
- Index: B-tree(model_artifact_id) [FK lookup; skip if covered by composite index prefix]

### Ownership and lifecycle

Private owner-controlled operational records; export/delete by owner with explicit erasure transaction and private-file cleanup.
