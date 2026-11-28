# Table-file supplemental attestation contract v1.1

This additive adapter contract keeps the sealed `northstar-table-files/v1` manifest, catalog, fingerprints, IDs and CSV bytes unchanged. `schema_amendment.json` defines the effective schema changes over that exact catalog hash. The original `SCHEMA_CATALOG.json` remains the immutable v1 baseline; consumers use `effective_catalog()` for the amended implementation. No B2 manifest or contract changes.

Live schema reconciliation retains Django's `BigAutoField` for the three
framework-owned auth join-table IDs, recorded separately in
`framework_schema_alignment.json`. The existing amendment bytes and their
supplemental attestation hashes stay unchanged.
These tables have no canonical CSV input; their IDs are not narrowed or
recreated. Native `geometry(Geometry)` and PostgreSQL's generic `geometry`
represent the same untyped native-geometry intent in the schema inspector;
the explicit SRID guards remain mandatory. Forward migration 0012 widens
dataset `payload_kind` from 16 to the catalog's 20 characters without changing
its vocabulary or any stored value.

Each supplemental JSON manifest is generated exclusively from verified canonical table files, exact FK ownership paths/counts and the original source/release/artifact links. It records the original publisher/source identity (including explicitly unknown origins), dataset, full original release descriptor, original ordered associations and their verified retained paths/SHA256/bytes. The relocation ledger resolves historical paths. The manifest is adapter evidence, **not a publisher-issued manifest**. Its own SHA256 is registered as a manifest-kind artifact.

Prepared payload artifacts are the **actual unchanged shared gzip CSV files**. A manifest identifies the precise release-owned row selection and count, following explicit dataset/series/layer/policy/match/group/feature keys. Sharing one physical table file does not assert that every row belongs to every release. No new observations or duplicated prepared fact files are generated. Every selected file has its own real SHA256/byte length/header/count in the sealed manifest.

Eligible numerical payloads require manifest + `prepared_observations`; spatial requires manifest + `prepared_spatial`; reference requires manifest + `prepared_reference`; relations requires manifest + `prepared_relations`. All prepared roles require kind=prepared. Existing numerical B2 checks remain intact. Source evidence and prepared descriptors must be verified before import; target counts/keys/values and complete source associations must reconcile before runtime finalization. Immutable release identity and finalized-child guards remain mandatory.

Only 36 of the 80 originally labelled numerical releases have SQL-ready scalar rows. The other 44 contain retained research/native/reference evidence with no eligible scalar payload. Their metadata/artifacts and any existing series are retained; supplemental manifests explicitly classify them `RETAINED_PENDING_NO_ELIGIBLE_SCALAR_ROWS`. They may have prepared-reference metadata associations but **cannot** satisfy numerical finalization and remain pending. This is not rejection or loss of the native evidence. FEMA's reference-only release represents retained risk artifacts, not invented normalized risk observations.

The four literal asset classifications are added to the documented vocabulary without changing their stored values. Instrument `identity_kind`, nullable `source_tradable` and `usage_restriction` separate source-scoped tradable-product references from nontradable French research universes, indexes and proxies. The derivation is explicit and tested in `classify_instrument()`. Original namespace, classification and definition are retained. A source tradability flag is not verified fees, holdings, suitability or forward-return approval. All held instrument-series histories remain research-only; numerical return_basis never converts a factor universe into an investable product.

Validation does not grant publication, property eligibility or forward-assumption approval. Table-file releases must not be published by the existing B2 startup workflow. No new acquisition, raw transformation or completed preparation run is part of this adapter.
