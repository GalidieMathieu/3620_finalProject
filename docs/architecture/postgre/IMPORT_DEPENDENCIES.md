# Import dependencies and lifecycle order

**Design sequence only. No commands, migrations, imports, publication, PostGIS installation or database connection were executed.** PostgreSQL remains one database in the Django modular monolith. The external pipeline retains acquisition/preparation ownership. This plan preserves the current B2 importer for its supported numerical products; separate future spatial/relation adapters must be authorized and validated before use.

## 1. Platform and schema prerequisites

1. Inspect the actual installed/live framework schema before creating future migrations. Keep default auth.User and existing integer user keys; preserve 13 current Market-data models and numeric(34,18) precision. Older proposed numeric(24,8) descriptions do not override migration 0003.
2. For a future spatial phase, choose and test a PostgreSQL 16-compatible PostGIS deployment. Current Compose image is not evidence PostGIS is installed. Extension/install/image changes are proposals, not part of this task.
3. Add approved private/Simulation/reference tables through reviewed Django migrations with explicit db_table names. Add composite owner guards, immutable snapshot/release guards, source geometry SRID checks and required indexes. All table definitions are canonical inTABLE_REGISTRY.md; no duplicate schema under a second database.
4. Before any nonnumerical release, extend only the relevant existing artifact-role choices and release-finalization guards by payload kind. Existing numerical validation, finalization, publication and artifact-size policies remain unchanged for v1. Configure separate bounded spatial/relation policies/limits; large paged sources may exceed current 100 artifacts-per-dataset limit. Do not silently weaken v1 limits or make a spatial CSV masquerade as market-observations/v1.

## 2. File eligibility and acquisition provenance

- Resolve the selected manifest and verified per-product artifacts from local controlled input. Current selected legacy export:market_import_drop/releases/v1-a 56128014 a 0 f 8 cb 65 fe 43 d 89/. Current D2 file workflow:d 2-888 ff 3309 e 4 b 82 fdf 6 d 92 e 7 e. These are transport/workflow identities, not interchangeable SQL  DatasetRelease IDs.
- Preserve source inputs, QA, dictionaries, receipts, quarantines and manifests as immutable public artifacts/external checksummed retention references. Deduplicate bytes by SHA256; record distinct acquisition events/receipts separately. Private documents never enter DataArtifact.
- Verify source-specific product/scope/metric/unit/namespace/segment/date policies before registering new observations. Eleven legacy v1 products currently have policy support; D2 products are pending/future, not approved by this document. FHFA state and partial tax remain blocked under current policies; no SAFMR acquisition is repaired.
- A manifest-only acquisition claim does not prove a live source; unknown publisher/acquisition times remain NULL. First receipt/import/publication timestamps have distinct meanings. No source re-download or preparation rerun is part of this order.

## 3. Public numerical branch (preserve B2 behavior)

1. Framework prerequisites, DataSource and MarketDataset identity; Geography and MarketMetric source definitions; immutable artifact bytes and descriptors.
2. Exact MarketSeries identity, with source/semantic uniqueness and meaningful nonnull dimensions. Native namespaces, reference periods, mixed segments, SA/NSA and percent/index/ratio definitions are not inferred from a filename.
3. Acquire per-dataset serialization locks; create a durable ImportRun. Calculate provenance-aware per-dataset release fingerprint including scope, contract, preparation and exact verified inputs. Existing identical accepted content is NOOP, not a new data population.
4. In a staging transaction, create pending DatasetRelease, ordered ReleaseArtifact links and all scalar MarketObservation s. Preserve source row location and bounded metadata; missing cells stay absent. Reject nonfinite/over precision/duplicate/mismatched-dataset rows. Stage complete configured scope, not an accidental partial merge.
5. Register optional verified HousingSegment/InstrumentSeries projections only from supported definitions; projections cannot manufacture unavailable type/bedroom or total-return data. Metadata corrections that change semantic identity require explicit new identity/policy/release; no re interpretation of prior series.
6. Finalize only after count/coverage/QA and required manifest/prepared artifact checks pass. Finalized observations/associations/releases become immutable. Numerical finalization is not weakened to accept arbitrary relation files.
7. Publish in a separate atomic transaction by locking MarketDataset, writing its DatasetPublication pointer and matching append-only PublicationEvent. Commit-deferred invariants require the pointer/event pair. Invalid candidates leave old publication intact. Publication is per dataset, not whole D2 workflow.

## 4. Spatial, geography and relation branches (future adapters)

1. Establish the native source Geographies and declared snapshot identifiers. Geography rows do not require geometry or a parent hierarchy; county/metro/place/ZIP/ZCTA/tax-area sources stay separate.
2. Register reviewed spatial products as separate datasets/releases, with payloadkindspatial/reference and appropriate manifest/prepared-spatial artifacts. Source layer identity includes dataset release/source ID/layer, actual source CRS and representation mode.
3. Stage SpatialLayer followed by SpatialFeature. Preserve all source rows/IDs/attributes/nulls/invalid geometry; validate native SRID against layer via composite FK and geometry SRID checks. Optional EPSG26912 analysis geometry needs explicit transformation provenance. No repair or source true-curve substitution is hidden. Build the selective analysis-geometry GiST index after bulk staging if appropriate; invalid source features remain stored but excluded from unreviewed financial use.
4. Stage GeographyFeature/GeographyRelation only for documented source identifiers and version-compatible mapping; no name-only joins. Multiple components/overlaps are allowed. Create versioned CoveragePolicy/Rule records without conflating display approval and property eligibility. Treat historical candidate flags and current display policy as distinct.
5. Finalize referenced feature-layer releases before relationship releases that cite them. Address match outcomes resolve exact address-feature keys; candidate arrays become zero/many candidate edges to exact selected parcel features. Same county/kind/source snapshots are cross-row validation requirements. Do not require address and parcel layers to have the same per-dataset SQL release ID: relation provenance pins both input releases.
6. Stage parcel-tax group counts and native candidate tax Geographies without expanding groups into certified parcel joins. Tax Geographies/nomenclature can precede rates/polygons independently; never force 1726 rate keys into 1705 polygon keys. Assessment year and taxable/exemption facts are separate unresolved evidence.
7. Stage directional postal ZIP/county crosswalks after explicit ZIP/county Geographies. Preserve year/quarter/direction and all exact ratios; verify directional origin, unique pairs, bounds and group sums. Do not create a ZCTA or parcel FK from a postal ZIP label.
8. Retain tax component source-cell CSV as an artifact preserving blanks; its non blank scalar observations are already represented in the numerical component dataset. Nomenclature retains duplicated native keys by source-row uniqueness.
9. Apply payload-specific complete-count/source-identity/QA/geometry/relation checks and immutable child guards before finalization/publication. Display/reference publication is not financial/property eligibility approval. No operation in this branch was run.

## 5. Private user records and reproducible scenarios

1. Existing auth user; optional profile; private evidence documents; source-independent financial accounts/income/expenses/goals/property and instrument references where real definitions exist.
2. Owner-matched balances/liability terms/positions/budgets/goal allocations/property units/quotes/costs and actual business records. Multiple private parents must share immutable owner_user_id via composite constraints; never trust request-supplied owner values.
3. Create Scenario then Revision as a draft staging aggregate. Copy the selected real baseline and exact user facts into versioned typed snapshots; edits do not alter original profiles. Record input origins and actual source/evidence hashes. Chosen assumptions remain assumptions; no invented observed values or implied legal rules.
4. Pin MarketInput release/series/date selectors and any CoveragePolicy used. Validate private RuleEvidence by input_scope_key (household or exact property subject); freeze its authority/effective-date context and review state. Draft associations must be completed before sealing; no race may append/change inputs after seal.
5. Seal the revision and associations atomically, recording canonical input hash and schema versions. Reject missing indispensable facts or unsupported measurement matches rather than inserting 0 or selecting an unlabeled regional fallback. Private operational records may later change; the sealed snapshot does not.
6. Create Run with engine/conventions/config hashes, explicit seed only if a separately justified stochastic model is authorized. Store monthly/summary Result cells, preserving units/currency/period/state and derived/scenario/forecast distinction. Terminal successful results immutable; failed/retried attempts retain sanitized diagnostic codes. This task validates no financial engine.
7. Create Comparison and its Item links only for same-owner eligible completed runs, with common starting resources, dates/horizon/currency and one baseline. Do not copy result tables for each comparison. At least two items and exactly one baseline are enforced when finalizing a comparison, not when creating its initially empty container.
8. Deferred Forecast Evaluation may be stored only with pinned target/input series/releases, model/baseline versions, chronological training/evaluation/origin, held-out metrics and calibration limitations. A revised historical snapshot cannot establish as-known publisher availability. No training, forecasts or calibrated probabilities were executed.

## 6. FK topological levels

These levels are mechanically derived from all simple canonical FK dependencies. Composite ownership/CRS guards reference the same existing parent direction; they add no cycle. A later implementation may order independent tables differently within one level. This is not migration code or permission to execute it.

| Level | Tables with parents in previous levels |
| --- | --- |
| 0 | `auth_group`, `auth_user`, `django_content_type`, `django_migrations`, `django_session`, `market_data_dataartifact`, `market_data_datasource`, `market_data_geography`, `market_data_marketmetric` |
| 1 | `auth_permission`, `auth_user_groups`, `customer_budget`, `customer_evidence_document`, `customer_expense`, `customer_financial_account`, `customer_goal`, `customer_income_stream`, `customer_profile`, `customer_property`, `customer_tax_profile`, `django_admin_log`, `market_data_marketdataset`, `simulation_comparison`, `simulation_scenario` |
| 2 | `auth_group_permissions`, `auth_user_user_permissions`, `customer_account_balance`, `customer_budget_line`, `customer_business_case`, `customer_goal_allocation`, `customer_liability_terms`, `customer_property_unit`, `market_data_acquisition_event`, `market_data_datasetrelease`, `market_data_instrument`, `market_data_marketseries` |
| 3 | `customer_business_cashflow`, `customer_position`, `customer_product_quote`, `customer_property_cost`, `customer_property_quote`, `market_data_coverage_policy`, `market_data_datasetpublication`, `market_data_geography_relation`, `market_data_housing_segment`, `market_data_importrun`, `market_data_instrument_series`, `market_data_marketobservation`, `market_data_releaseartifact`, `market_data_spatial_layer`, `market_data_tax_nomenclature`, `market_data_zip_county_crosswalk` |
| 4 | `market_data_coverage_rule`, `market_data_parcel_tax_group`, `market_data_publicationevent`, `market_data_spatial_feature`, `market_data_validationissue`, `simulation_revision` |
| 5 | `customer_property_reference`, `market_data_address_parcel_match`, `market_data_geography_feature`, `market_data_parcel_tax_candidate_key`, `simulation_market_input`, `simulation_rule_evidence`, `simulation_run` |
| 6 | `market_data_address_parcel_candidate`, `simulation_comparison_item`, `simulation_forecast_evaluation`, `simulation_result` |

There are no FK cycles among 69 canonical tables. Existing publication pointer/event consistency is a transaction invariant, not a circular parent-FK requirement. Series/Geography do not depend on private property or spatial eligibility; source tax keys do not require certified property joins.

## 7. Erasure, retention and safe failure

Public source/series/artifact/release/history rows are retained, protected and independent of user deletion. Private owner erasure is explicit and authenticated: remove comparison links, derived results/evaluations/runs, revision market/rule associations and revisions/scenarios, then private property/account/goal/business dependents, evidence documents and private files, profile and optionally auth user; framework sessions/tokens are in validated through standard mechanisms. Reverse topological owner-row order provides a safe base, adjusted for framework lifecycle and deferred constraints.

Sealed rule evidence protects cited private documents. An owner can erase the dependent scenarios and evidence, not leave an ostensibly reproducible sealed revision pointing to a deleted legal document. Optional mutable quote/balance evidence may be SET NULL by ORM before deletion; composite owner guards are deferred so only the optional parent pointer changes, never owner_user_id. Implement file deletion after successful DB commit with idempotent cleanup/retry; no background-job table/queue is introduced by this design.

Failed staging rolls back candidate rows but leaves independent audit outcomes and valid previous publication untouched. Artifact orphan cleanup requires a separately reviewed retention policy; no automatic deletion of source or prepared files. A private erasure must never cascade into public market histories. No DB state, active release, source file or import drop was changed here.
