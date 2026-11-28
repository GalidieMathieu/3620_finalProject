# Northstar prepared spatial contracts v1

These file-only contracts extend the external Python workflow. They do not change
`contracts/v1/`, define database models, enable PostGIS or authorize publication.

`northstar-spatial-features/v1` consists of one GeoPackage per source snapshot,
with a `features` layer and a JSON quality descriptor conforming to
`dataset.schema.json`. Keep the source CRS, every source feature, native attributes,
missing values, invalid geometry and duplicate business identifiers. GeoPackage
FID is a storage key only. Original source bytes remain in the raw snapshot.

| Prepared attribute | Definition |
|---|---|
| `ns_record_id` | Unique `source_id:source_OBJECTID`; snapshot identity, not a stable property identity across releases |
| `ns_source_oid` | Exact original object ID as a string; shapefile FID is zero-based within the preserved source snapshot |
| `ns_source_id` | Basic/LIR county, address county or tax-map dataset identity |
| `ns_county_fips` | Five-digit county FIPS; never the Utah county ordinal |
| `ns_source_vintage` | Native ASOF/LoadDate/ParcelYear when available, otherwise the explicit source label; not automatically assessment year |
| `ns_geometry_missing`, `ns_geometry_valid` | Independent missing/empty and geometry validity flags; invalid source geometry remains present |
| `ns_outside_source_county`, `ns_crosses_county_boundary` | Representative-point/county and whole-feature boundary QC; meaningful only where `ns_county_boundary_checked=true` |
| `ns_county_boundary_checked` | Whether a county boundary was actually tested; false for the statewide tax layer |
| `ns_display_candidate` | Valid representative point in an approved county or northern-Utah municipal reference; geographic context only |
| `ns_coverage_class` | `primary_geographic_reference` or `research_or_boundary_review`; never customer address eligibility |
| `ns_property_eligible` | Always false in D2 |
| `ns_geometry_mode` | Publisher original, native Esri coordinates, or separately requested publisher linearization |

GeoPackage stores booleans as integer/boolean fields. Dates may use the driver's
date representation; the unchanged original retains native source encoding.
The QA descriptor records exact fields, CRS, source-ID reconciliation, missing
attributes, duplicate business keys, geometry counts and vintage distributions.
Source attributes beginning `ns_` are rejected to prevent namespace collisions.

Utah Basic and Juab LIR include native true curves which GDAL cannot faithfully
read. Their raw curve exports remain original. Prepared geometry uses separately
acquired, verified publisher-linearized coordinates. It is labelled as an analysis
representation; no automatic validity repair or unreviewed approximation is
declared suitable for financial parcel calculations.

Tax-area polygons preserve the publisher's `Rate` field, including all zero
placeholders. That column is **not an adopted tax rate**. Final rates remain
separate numerical observations keyed by tax year, county ordinal, area ID and
extension. Invalid tax polygons are flagged, retained and excluded from any future
financial use until reviewed.

## Relations: `northstar-spatial-relations/v1`

CSV relation files are UTF-8, retain identifiers as strings and use JSON arrays
for one-to-many candidates. Never coerce missing identifiers to zero or remove
leading zeros. Numerical allocation ratios are exact Decimal text. Relation
types and required fields are defined in `relations.json`.

- Address/parcel: unique address record ID, county FIPS, literal source parcel ID,
  all intersecting prepared parcel record IDs, classification, and explicit false
  property-use approval. Classes are `VERIFIED_IDENTIFIER_MATCH`,
  `UNIQUE_SPATIAL_CANDIDATE`, `AMBIGUOUS_MATCH`, `CONFLICTING_INFORMATION`, `UNMATCHED`.
  A verified identifier match requires a unique literal county-qualified source ID
  and intersecting geometry; it is not ownership, residency, mailing or tax proof.
- Parcel/tax: source dataset, county FIPS and ordinal, original TAX_DISTRICT,
  source ASOF, rate year, exact/extension/normalization/unmatched classification,
  candidate area keys, represented feature count, assessment-year-verified=false
  and property-use-approved=false. Literal ID similarity never certifies the join.
- HUD ZIP/county: source year/quarter, direction, postal ZIP, county FIPS,
  residential/business/other/total allocation ratios, origin identifier and false
  property-use approval. The origin denominator differs in each direction. Postal
  ZIP is not ZCTA; zero residential allocation can be genuine.
- Tax nomenclature/components: original year/county/area/extension, source page,
  descriptions/entity codes and separate certified/proposed/adopted cells. Duplicate
  nomenclature keys and blank component cells remain intact for audit.

The full 13-county parcel coverage, whole Utah County, statewide tax maps and
statewide HUD relations are preserved. Eight research counties and southern Utah
County do not become customer coverage. Source dates, fiscal/program years,
reference geometry snapshots and preparation dates remain distinct. Every D2
artifact awaits the next independent readiness audit.
