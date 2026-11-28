> Historical input document. Current executed results and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`. Older zero-download and 43-test statements below describe the incoming package.

# Approved Utah customer-facing region and geography verification

- **Fully covered counties:** Weber (FIPS `49057`), Davis (`49011`), Salt Lake (`49035`), Morgan (`49029`).
- **Partial:** Utah County (`49049`), north of Provo's approximate **southern municipal latitude**. This includes the cities Lehi, American Fork, Pleasant Grove, Lindon, Orem and Provo; other cities are included or excluded using their official representative points. This is **not all Utah County**.
- **Background research only:** existing Salt Lake City, Ogden, Provo, Logan metro histories. Logan does **not** expand customer scope to Cache County.

Official polygon services: [Utah county boundaries](https://services1.arcgis.com/99lidPhWCzftIe9K/ArcGIS/rest/services/UtahCountyBoundaries/FeatureServer/0), [municipal boundaries](https://services1.arcgis.com/99lidPhWCzftIe9K/ArcGIS/rest/services/UtahMunicipalBoundaries/FeatureServer/0), and [approximate ZIP polygons](https://services1.arcgis.com/99lidPhWCzftIe9K/ArcGIS/rest/services/UtahZipCodeAreas/FeatureServer/0).

**Verification state:** The actual current GIS polygons could not be downloaded in this runtime. Geometry code has passed synthetic fixture tests only. The final allowlist, exact number of cities and ZIPs, and exact latitude cutoff **have not been verified live**. Never hardcode them from memory. Once network access works, generate maps and visually inspect Lehi, Provo, Springville, Eagle Mountain, Saratoga Springs, and boundary-crossing ZIPs to validate edge cases. Census *place* polygons and UGRC municipality boundaries can disagree; don't equate their IDs blindly. FIPS and Zillow RegionID must remain separate.

## Important source distinctions

- A metropolitan statistical area can include many towns and counties outside the approved border.
- A USPS ZIP does not imply a unique town, county or stable land polygon. A Census ZCTA is a separate geographic approximation.
- A 2024 ACS Utah County aggregate covers the entire county. The code marks it non-customer-eligible rather than representing it as the northern corridor.
- A city's name matching an official municipality is not sufficient to prove Zillow's historical geographic boundaries were identical to the 2026 official polygon.
