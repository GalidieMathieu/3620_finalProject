# Northstar expansion v4 contracts

New namespace only. Existing `contracts/v1` and `contracts/spatial/v1` are unchanged.
Release: `v4-fa705c1c85f0ef84a1f24149`. This is an offline import specification; no application model or importer implementation is included.

CSV: UTF-8, RFC4180 quoting, header, comma delimiter, LF, deterministic gzip, literal `\N` is SQL NULL. Empty source strings remain empty strings. All `src_` fields are exact native TEXT, including source suppression tokens, zero-padded identifiers and reported negative codes. Native fields must not be silently cast in staging. Typed derived columns have the exact PostgreSQL types in table_contracts.json. NUMERIC is unconstrained decimal to preserve source precision. Dates are ISO8601, times timezone-aware. The four `ns_` fields identify the immutable release, artifact SHA256, source member and positive row ordinal. They are the physical PK, not a claim of semantic uniqueness.

Measurement definitions, reporting periods, units, survey weights, missingness, derived formula and licensing live in each descriptor. ACS E/M fields retain estimate/MOE semantics and negative-code masks. Native 1-year and 5-year records are never pooled. FHA/FHFA categories are not literal square feet or joint comparables. Monthly adjusted-close ratios and French Mkt-RF+RF are separately labelled research return proxies, never yields or guaranteed investor performance. Source-specific factors remain factors.

FEMA GeoJSON is EPSG4326 with native attributes retained in JSONB; proposed PostGIS conversion checks validity without repairing source geometry. Geographic namespaces and vintages must be joined explicitly. Municipality display flags do not authorize parcel/address/property eligibility.

Import schema is a separate proposed `northstar_expansion_v4` schema. `08_integration_plan` in the release reports provides DDL, keys, indexes, typed views, exact COPY layouts, validation and rollback. Quarantined tables are deliberately absent from load order. Restricted research tables require explicit import opt-in and cannot become public by importing them.
