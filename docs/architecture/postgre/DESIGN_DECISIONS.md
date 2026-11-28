# Design decisions, compatibility and unresolved questions

Design date: November 13, 2026. The current user request authorizes database architecture documentation under this directory. It does not authorize a B3 implementation, new Django models, migrations, imports, collectors, publication or data repair. Existing AGENTS.md phase boundaries and contracts remain in force for execution. This package defines a reviewable future target, preserving completed work.

## Evidence precedence

1. Current task and current repository models/migrations/contracts are authoritative for what exists and what may change now.
2. Implemented B2 source is in `backend/apps/market_data/models.py`, migrations 0001-0003, prepared_import/policies.py and IMPORTER.md. It uses 13 models, real immutable release/publication guards and numeric(34,18). Earlier architectural text specifying numeric(24,8), no importer or unavailable tax PDF is historical context, not current truth.
3. Selected local pointers are `market_import_drop/manifest.json` and `data/reports/acquired/manifest.json`. The former has 11 validated policy-supported entries plus 2 blocked; D2 has 8 numerical and 32 spatial products, all unapproved for new publication in this task.
4. The original product PDF (`../market_data/source_documents/Northstar_README_GitHub_Links(2).pdf`, pp1-4,8-12) establishes onboarding, saved private financial baseline, goals, monthly scenarios, Housing Explorer, reproducibility, private export/deletion and future evaluated aggregate forecasts. Its frontend screenshots use example data. The current React shell only checks health; Customer/Simulation have no models.py.
5. The completed independent data audit under `audit_outputs/northstar_data_audit/20261112T060535441038Z/` records 52 primary products and 32 scenario input assessments. It expands research discussion, not automatically productV 1 scope. Original individual-stock-picking exclusion remains. D1/old source reports may use earlier readiness terms; data suitability does not establish application behavior.

No software stack was started or queried against a live database. Framework schema details are expected standard Django 5.2.19 and must be compared to actual installed migrations before implementation. Stored source documentation was read locally; no current publisher/rule/license validation was performed.

## Recorded decisions

### DD 01 - One existing database and modular monolith

Retain Django Customer, Simulation and Market-data ownership in one PostgreSQL 16 database. Keep the default public schema and existing physical table names. New explicit customer_ /simulation_ /market_data_ names avoid accidental renaming from Django defaults. There is no microservice, second database, event broker, time-series database or object-store service requirement. Controlled filesystem/artifact storage is an application concern, not a new service.

### DD 02 - Reuse 13 implemented market entities

Do not replace the existing source/dataset/geography/metric/series/artifact/release/observation/import/issue/publication/event architecture. Preserve source- and semantic series unique keys, all protected relationships, exact numeric(34,18), immutable finalized snapshots, durable attempts and atomic pointer/event publication. Existing code/contract paths remain unchanged. General per-indicator tables for CPI/rent/home prices/unemployment would duplicate the same time-series model and are not proposed.

### DD 03 - Separate byte identity, source identity and acquisition history

DataArtifact deduplicates public bytes by SHA256. A receipt/source event is a different fact: the same bytes can be retrieved multiple times or cited by multiple source products. Proposed AcquisitionEvent keeps dataset/artifact/receipt/time/URL/version evidence without overwriting the first artifact metadata. Unknown acquisition/publisher times stay NULL; first_seen/import/publication are not substituted. Private evidence uses a separate owner-scoped document table and private storage; public artifact deduplication must never merge user documents or expose their hashes/paths across users.

### DD 04 - Explicit minimal changes to existing core, not silent redesign

The following changes are proposals for a separately authorized implementation:

| Existing object | Proposed change | Why / compatibility guard |
|---|---|---|
| MarketDataset | Add payload_kind, default numerical; immutable after registration | Distinguish numerical/spatial/relation/reference release validation; existing rows/identities remain numerical. Include payload kind in future release fingerprints. |
| ReleaseArtifact.role choices/check | Add prepared_spatial and prepared_relations | File-derived nonnumerical products must not masquerade as prepared_observations; existing five roles unchanged. |
| DatasetRelease finalization trigger/services | Select required prepared role by dataset payload kind; retain manifest, count/source/QA checks | Existing numerical releases keep the exact current manifest+prepared_observations requirement; pending staging/final immutable semantics remain. |
| Public extension child tables | Add source/release ownership locks and finalized-child immutability | Current observation guards do not automatically protect new spatial/relation rows. Each layer/relation must pass its own adapter checks. |
| Geography.level | Optional later source-documented global level | Only for a genuine globally applicable investment series; current geography identities not retagged and no invented US/city scope for non spatial assets. New product policy required. |
| Importer allowlists/contracts/limits | Future explicitly reviewed product/metric/geography/scope and streaming spatial/relation adapters | Exact 19-column shape alone does not authorize D2. Keep contracts/v1 unchanged; future contracts/version negotiation separate. Existingv 1 limits remain, especially file/metadata/artifact counts. |
| Database runtime | Optional authorized PostGIS and GeoDjango-compatible backend/dependencies | Current PostgreSQL setup is not proof PostGIS is installed; no deployment change in this task. |

Do not modify old B2 release fingerprints or re publish them as a side effect of defaults. D2 source_code aliases such as utah_tax_commission versus older utah_property_tax require explicit adapter identity review; never rename immutable DataSource identities by similar publisher labels. Metadata that changes unit/segment/methodology or geography boundary identity requires the corresponding new identity rather than re interpretation of old rows.

### DD 05 - Versioned geographic identity, no universal parent tree

Retain Geography(namespace,external_code,boundary_version) and its current level. A Zillow metro/city, Census place, municipal polygon, county, postal ZIP, ZCTA, tax area and parcel are not interchangeable. Proposed GeographyFeature bridges source boundary components only with reliable identifiers/vintages. GeographyRelation supports reviewed/candidate cross-namespace mappings and overlaps, not an assumed containment tree. Source snapshots can change; unknown historical boundary versions remain unknown.

CoveragePolicy/Rule version display decisions separately from geo metric review/property eligibility. Four full counties (Weber,Davis,Salt Lake,Morgan) plus approved northern Utah County municipalities through Provo are the customer reference. Whole Utah County, Logan and extended parcel counties remain research/context. Current 69 municipal display entries retain 13 review flags; old 56 unconditional municipality flags are not the same policy. Postal ZIP display does not approve every address. A revision pins any policy it actually consumes.

### DD 06 - Source features are not canonical owned properties

A spatial feature is one source/snapshot/OBJECT ID record. Basic andLIR overlap, include non housing property and duplicate business IDs; no unique global PARCEL_ID or address business key is claimed. A private property is an owner-described subject/comparable, including external locations supplied manually. Only a reviewed/candidate Property Reference bridges it to a public feature; that bridge does not certify ownership, primary residence, tax exemption or allowed use. No tenant, booking, landlord operations platform or public property sale-deed dataset is invented.

### DD 07 - Preserve spatial geometry and CRS honestly

SpatialLayer declares native SRID and representation mode; SpatialFeature stores prepared native-CRS geometry with a matching layer/SRID composite FK. Actual D2 sources use EPSG3857 except tax EPSG26912. Generic geometry(Geometry) permits per-layer native SRID s; only optional analysis geometry uses fixed EPSG26912 and a selective GiST index. Future GeoDjango mapping/migrations for the generic native-SRID field must be integration-tested; this design does not claim a particular field setting already works.

Native CRS does not mean original true-curve geometry: Utah Basic/Juab LIR prepared representations use separately acquired publisherlinearization; original Esri curves remain artifacts. Null/empty/invalid geometry is retained, never silently repaired; no storage CHECK requiring ST_IsValid would discard it. Financial use remains gated. No mixed-SRID native geometry GiST query is assumed safe; queries use layer/native SRID filters or the single-SRID analysis geometry. PostGIS-owned spatial_ref_sys and PostgreSQL catalogs/views are platform-managed, excluded from the 69 application/framework table count; applications do not recreate them or own their contents.

### DD 08 - Candidate relationships preserve uncertainty and denominators

Address-to-parcel outcomes retain every candidate edge and the literal source identifier. Unique identifier+int er section means that limited source match, not ownership/tax certification. The 1009 parcel-tax source rows are grouped representations of 1275235 LIR features; they do not become per-property joins. Exact/normalized-review/unmatched classes and false assessment/use flags remain. Tax rate keys and tax polygons have different denominators (1726 versus 1705); an FK from candidate key directly to a guessed polygon would be false. Directional ZIP/county allocation ratios retain origin/year/quarter/exact Decimal and genuine zero residential allocations; ZIP isnot ZCTA and ratios are not reciprocity/household or rent attribution.

### DD 09 - Explicit measurement definitions and source-specific projections

Generic metric/series/observation storage remains normalized. HousingSegment is a typed projection only from publisher definitions: unsegmented/unknown stays unsegmented/unknown; exact 4 is not 4+; HUD bedroom 0-4 gross policy rent differs from observed lease, typical ZORI asking-market rent and ACS occupied gross rent. Zillow mixed-type data cannot be split into apartment/detached bedroom comparables. Known semantic projection changes require versioned evidence/new identity as appropriate; sealed snapshots retain the exact interpreted definition/version.

InstrumentSeries attaches an actual source-identified investable asset to a verified return definition/currency/distribution treatment. Price return, total return, reinvested index, yield and distribution are distinct; CPI/FHFA/PMMS/ZHVI are not security total returns. Such histories are not held locally. No price/return/rental/source rows are generated to make future schemas appear populated. Historical calculated inflation/change/volatility are helper/result values, not automatically stored as observed measurements.

### D D10 - Source data quality is not fixed by database design

Preserve source scale and missingness. CPI October 2025 is absent; no imputation. ACS is the 2020-24 survey with 90%MOE/suppression/censoring context; two finite special values have missing MOE and require annotation-aware interpretation. Redfin Morgan 100.12%bounded share matches its source but requires review;34 negative adjusted metro cells remain quarantined. Insurance has 228 hypothetical offers/92 unoffered, not personal quotes; held locations include Ogden,Taylorsville,Fill more,Hurricane, with no automatic customer coverage. Hypothetical 2025 year labels and HUD fiscal endpoints are not verified future observations. Do not auto-clamp, discard or accept warnings without reviewed policy and new release; no active records or originals changed.

### D D11 - Real user baseline versus scenario choices

Normalize owner accounts, dated balances, recurring/one-off income/expenses, liabilityterms, goals/budgets, chosen holdings/products and property/unit/quote/cost records. No bank transaction ingestion, householdsharing model or forced monthly re-entry. Actual household/private facts cannot be supplied by Census income or national mortgage rates. Private quotes distinguish exact price/rent/rate/date/period/fees, furnishing/utilities and owner evidence. Cost amount versus percent/base is explicit; monetary tax bills need real taxable/assessment/exemption facts, not LIR ASOF or tax-map Rate zero.

The quote and deferred contract schemas are proposals justified by actual input requirements. Empty JSON objects or NULL unknowns never satisfy missing required facts. Product terms for sophisticated deferred instruments require their own versioned validated schema, not generic assumptions about payoff/returns.

### D D12 - Deliberate immutable input snapshot duplication

Operational private records are normalized and editable. A Revision deliberately copies the exact selected baseline and chosen property/investment facts into typed versioned JSON objects; this prevents profile edits from changing past results. Snapshots are bounded schema-controlled aggregates, not an untypedEAVstore or a substitute for normalized source records. Every leaf has unit/currency/frequency/origin and evidence/proxy/assumption status. MarketInput pins exact immutable series/release/date selection; any used CoveragePolicy is pinned; source spatial/reference evidence used as a fact is frozen with source keys/artifact hashes in provenance, not inferred by labels.

Draft revision+market/rule associations seal atomically; prohibit late insert/update/delete after seal except owner erasure. RuleEvidence additionally scopes household/property subject, authority, effective bounds and review state; unknown permission/current law remains unknown. Private rule documents are protected while a sealed scenario cites them. Full input schemas and size/validation contracts are in SNAPSHOT_AND_MEASUREMENT_CONTRACTS.md.

### D D13 - Private ownership at service and database boundaries

All proposed Customer/Simulation rows have immutableowner_user_id. Parent tables expose UNIQUE(id,owner_user_id); every cross-private-parent relationship has additional composite owner FKs with compatible types. Property unit/quote/cost additionally check same property/owner. Owner IDs come from authenticated server context. Framework groups/model permissions alone do not isolate objects. Future RLS is optional defense in depth requiring correctly scoped pooled connections; baseline B2 does not claim it is configured.

Django PROTECT/SET NULL/CASCADElabels describe ORM policy; SQL FKs/explicit composite guard DDL need careful implementation. Deferred NO ACTION composite guards allow optional nullable parent pointers to be cleared before commit while owner remains fixed. Owner erasure proceeds in reverse dependency order; it never cascades into protected public histories. Logs and error payloads omit financial values, raw SQL and document contents.

### D D14 - Reproducible results, not a financial-model validation claim

Run records engine/conventions/config hashes, source selectors and optional explicitly justified randomseed. Result cells store named unit/currency/subject/period, value-state and derived/scenario/forecast origin; unavailable means NULL, never 0 default. Period 0 explicit summary avoids fictitious dates; monthly cells align to revision horizon. Common starting re sources/horizon/currency are checked before comparisons; comparison links reuse run results. Successful sealed results immutable; edits/retries create revisions/runs.

No formula, net worth treatment, investment suitability or probability was validated here. Avoided rent is represented by full housingcashflows, not new income; separate-rental cases keep own-residence rent. Leasearbitrage has no property appreciation. These are input/result-meaning requirements, not executed financial calculations.

### D D15 - Deterministic stress first; forecasts are deferred and separately labeled

The original product favors disclosed short/long-horizon assumptions over promises. Input shocks/low-base-high paths and return/vacancy choices are user editable assumptions. Deferred Forecast Evaluation stores target, cutoffs, origin, horizon, model/baseline versions and actual held-out/calibration metrics only after separately executed research. No individual-stock prediction feature, random split validation, future-data leakage, made-up intervals or loss probabilities. Lack of historical source-publication vintages can block as-known backtesting even when a revised long history exists.

### D D16 - Practical scope, no invented duplicate tables

The 69 canonical tables include 10 expected framework tables,13 implemented market tables and 46 proposed extensions.17 application area views plus 32 individual scenarioERDs reuse them; shared table definitions never diverge. Optional advanced business/instrument/forecast tables are explicitly deferred. No table per F-ID, no separate CPI/rent/price copies, no operational tenant/booking/user-sharing/subscription infrastructure, no duplicate SQL scalar import of tax source cells or candidate/import drop/staging copies. Snapshot duplication is controlled reproducibility, not additional market observations.

## Open questions before implementation

| Question | Current boundary / next review |
|---|---|
| Which research scenarios are actually enabled first? | Core PDF use cases first;F13-F32 research designs do not authorize advanced implementation. |
| Exact onboarding/input/result/product-contract schemas and retention? | Proposed types/origins/units/constraints are specified; final user-facing form/API schema/version policy and retention duration require owner review. |
| Auth registration/email policy? | Retain current default auth.User; email uniqueness/login/verification unspecified, no user model swap or verification table fabricated. |
| PostGIS/GeoDjango deployment and native geometry type integration? | Choose approvedP G16-compatible image/extension, test native SRID storage/transformlineage and read query plans separately. |
| Which D2 products/scopes/metrics become accepted? | All pending; review current allowlists, full research scope, sourcealiases and source quality anomalies; v1 contract unchanged. |
| Exact taxable assessment/exemptions/property-use evidence? | Complete 2025 PDF exists; property-specific/year/permission relationships unresolved. |
| Joint comparable rents and investment total-return histories? | Missing; named actual user quotes can support narrower scenarios; no fabricated market measurements. |
| Rule authority/currency/fees/mature product constraints? | Require actual per-subject contract/evidence and current validated rules; empty JSON/unknown metadata is not enough. |
| Public source redistribution and private document retention? | Locally documented limitations only; no blanket publication or license claim. |
| RLS, cleanup scheduling, large spatial performance? | Review threat/query/retention requirements; do not introduce unrequested queues/partitioning/services prematurely. |

Every proposed table has a concrete requirement/dataset justification in TABLE_REGISTRY.md. All import dependencies, exact source file mappings and generated diagram check outcomes are separate linked documents. No unresolved question is silently treated as solved or as a claim that software was implemented.
