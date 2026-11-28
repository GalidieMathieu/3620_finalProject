# Northstar Phase 1 and Phase 2: verified data handoff

Review date: November 8, 2026. Generated UTC: 2026-11-09T01:59:33.618620+00:00.

## Result

15 of 16 configured official sources were acquired with verified hashes. Twelve statistical datasets were prepared and reconciled against their raw observations, and three official GIS datasets were checked against complete feature-ID lists and preserved HTTP response pages. There are 71,501 prepared statistical rows. This is a verified partial release, not a claim that every acceptance criterion is complete.

The only missing source original is the Utah 2025 tax-area PDF. The supplied four-row Morgan excerpt remains explicitly labeled as an inherited browser transcription. It is not a substitute for the PDF or for five-county tax coverage.

46 tests pass. Independent checks found no duplicate prepared series-period keys, invalid dates, non-finite observed values, or unexplained value changes. Missing observations were retained. No imputation, forecasts, financial calculations, database ingestion, backend, or frontend was implemented.

## Source-by-source completion

| Source | Status | Actual result |
|---|---|---|
| `gis_counties` | Acquired and geographically reviewed | 29 official features; original response pages and IDs reconciled |
| `gis_municipal` | Acquired and geographically reviewed | 261 official features; original response pages and IDs reconciled |
| `gis_zips` | Acquired and geographically reviewed | 302 official features; original response pages and IDs reconciled |
| `zhvi_metro` | Prepared and reconciled | 1,284 rows; 4 geographies; 65 missing values; 2000-01-31 to 2026-09-30 |
| `zhvi_city` | Prepared and reconciled | 19,581 rows; 61 geographies; 686 missing values; 2000-01-31 to 2026-09-30 |
| `zhvi_zip` | Prepared and reconciled | 28,248 rows; 88 geographies; 2,944 missing values; 2000-01-31 to 2026-09-30 |
| `zori_metro` | Prepared and reconciled | 564 rows; 4 geographies; 85 missing values; 2015-01-31 to 2026-09-30 |
| `zori_city` | Prepared and reconciled | 6,345 rows; 45 geographies; 3,847 missing values; 2015-01-31 to 2026-09-30 |
| `zori_zip` | Prepared and reconciled | 10,152 rows; 72 geographies; 6,591 missing values; 2015-01-31 to 2026-09-30 |
| `fred_mortgage30us` | Prepared and reconciled | 2,902 rows; 1 geographies; 0 missing values; 1971-04-02 to 2026-11-05 |
| `fred_cpiaucsl` | Prepared and reconciled | 957 rows; 1 geographies; 1 missing values; 1947-01-01 to 2026-09-01 |
| `fhfa_state` | Prepared and reconciled | 206 rows; 1 geographies; 0 missing values; 1975-03-31 to 2026-06-30 |
| `fhfa_metro` | Prepared and reconciled | 824 rows; 4 geographies; 96 missing values; 1975-03-31 to 2026-06-30 |
| `tax_area_2025` | Blocked | Original PDF download failed; four-row inherited excerpt only; full extraction and page audit unresolved |
| `acs_2024_counties` | Prepared and reconciled | 30 rows; 5 geographies; 0 missing values; 2024-12-31 to 2024-12-31 |
| `acs_2024_places` | Prepared and reconciled | 408 rows; 68 geographies; 5 missing values; 2024-12-31 to 2024-12-31 |

Exact official URLs, retrieval times, raw paths, sizes and hashes are in `03_quality_reports/source_completion.csv` and `source_provenance.json`. `http_response_provenance.json` preserves request parameters without the Census key, and records hashes and retrieval times for the API response bodies. GIS GeoJSON assemblies and formatted Census JSON are identified as assembled/reformatted representations; their byte-original HTTP responses are retained separately and reconciled.

## Geographic coverage and review

The coverage polygon contains all official Weber, Davis, Salt Lake and Morgan County polygons. Utah County is clipped at latitude 40.1858086496701, the southernmost extent of official Provo geometry. About 37.87% of the Utah County polygon is retained in geographic-degree area. This ratio is diagnostic, not a geodesic land-area estimate.

The current filters retain 69 distinct municipalities and 101 approximate ZIP candidates. Of these ZIPs, 52 cross the geometric coverage boundary and 49 are contained. All cross-boundary ZIPs require review, including very small overlaps. These polygons describe approximate USPS ZIP areas, not Census ZCTAs. Neither GIS overlap nor a ZIP match establishes address eligibility.

Official municipality features split Draper and Bluffdale at county boundaries. They are now dissolved by official municipal FIPS before filtering, retaining all component object IDs and original names. The verified Magna City / Magna label difference is handled explicitly, with the source label preserved. The Census place join uses municipal FIPS so Copperton, Emigration Canyon, Kearns, Magna and White City metro-township labels are not silently dropped. All Census place rows remain flagged as requiring historical-place-versus-current-municipality review through their geographic precision and false customer-coverage flag.

Three maps were rendered and visually inspected: `03_quality_reports/maps/county_coverage.png`, `boundary_cities.png`, and `zip_candidates.png`. The nine requested boundary cities were reviewed: Provo, Springville, Lehi, American Fork, Pleasant Grove, Lindon, Orem, Eagle Mountain and Saratoga Springs. The eight northern cities are retained. Springville is excluded from the municipality allowlist, although approximately 6.19% of its polygon intersects the latitude-based regional approximation. This is why `customer_coverage.geojson` must not be used as a final legal or parcel-eligibility boundary. Municipal holes are not missing county coverage; the full-county region also includes unincorporated land.

Small disagreements exist between independently maintained official polygons. For example, the Cache/Weber seam intersects by about 8.68e-10 of Cache's polygon area. Cache is not an approved customer county; no Cache county survey values are admitted. Logan remains research-only, and every metro value is labeled a metro proxy. Exact seam values and all candidate municipality decisions are in `municipal_boundary_review.csv` and `independent_live_validation.json`.

The region is geographically covered by the polygon, but not every locality has a Zillow series. ZHVI has 61 cities and 88 ZIPs; ZORI has 45 cities and 72 ZIPs. ACS includes all 29 counties and 334 places in raw form, with five county proxies and 68 municipal-place candidates in the prepared subset. Full Utah County ACS aggregates are explicitly outside the approved partial-county customer geography. Unmatched places and unavailable housing histories are not fabricated.

## Missing data, uncertainty and definitions

| Time series | Leading missing | Internal missing | Trailing missing |
|---|---:|---:|---:|
| fhfa_metro | 96 | 0 | 0 |
| fhfa_state | 0 | 0 | 0 |
| fred_cpiaucsl | 0 | 1 | 0 |
| fred_mortgage30us | 0 | 0 | 0 |
| zhvi_city | 684 | 2 | 0 |
| zhvi_metro | 65 | 0 | 0 |
| zhvi_zip | 2,942 | 2 | 0 |
| zori_city | 3,834 | 13 | 0 |
| zori_metro | 85 | 0 | 0 |
| zori_zip | 6,572 | 19 | 0 |

CPI has one missing observation, October 2025, which is preserved as missing. ACS place estimates have five missing/suppressed estimates and seven missing/suppressed MOEs. Raw Census sentinel codes are retained alongside numeric fields. The survey is the 2020–2024 five-year ACS, with 90% margins of error; it is not a 2024-only observation. The nominal date 2024-12-31 labels the vintage, not an event date. `series_coverage.csv` gives 719 series/metric coverage records including all-missing survey metrics.

Zillow RegionIDs, size ranks, geographic source metadata, category, smoothing and seasonal-adjustment labels are retained. ZHVI is a dollar-denominated typical-home-value estimate, not a transaction price. The selected filename contains `tier_0.33_0.67`; Zillow's current research-page prose describes the typical-home range as 35th–65th percentiles. Preserve both the exact dataset identifier and current publisher definition; do not silently rename one into the other. ZORI is dollar-denominated typical observed monthly market rent from a repeat-rent method, not ACS median gross rent. The selected ZORI series is smoothed and not labeled seasonally adjusted.

FRED mortgage rates remain percentages, not fractions, at their native weekly dates. They are national observations, not Utah quotes. FRED CPI is the seasonally adjusted monthly CPI-U index with 1982–1984=100, not an inflation percentage. The Freddie Mac PMMS methodology changed in November 2022; this is a series comparability caveat, not a reason to alter historical rows.

FHFA files are headerless: state has four columns and metro has six, including CBSA identifier and index standard error. Values remain all-transactions, not-seasonally-adjusted indexes based on sales prices and appraisal data. The state base is 1980Q1=100; the metro base is 1995Q1=100. Parenthesized standard errors are parsed as positive uncertainty magnitudes while retaining the original tokens. Missing `-` observations are not filled. No confidence intervals or forecasts were invented.

The prepared datasets contain no changes exceeding the existing monthly 30% flag threshold. This is a narrow automated outlier screen, not proof that every smaller fluctuation is economically plausible. Source values were independently reconciled before this statement.

## Verified corrections only

1. Replaced the local-DNS veto with actual HTTP attempts, because the configured proxy successfully resolves official hosts despite local DNS failure.
2. Added the documented FHFA headerless layouts, correct base periods, CBSA keys, standard-error parsing and raw tokens. Fixed raw row counts so the first data row is not mistaken for a header.
3. Retained Zillow metadata previously dropped from the prepared export.
4. Dissolved split municipal features by FIPS, preserved component IDs, and fixed the verified Magna label mismatch.
5. Used official place identifiers for Census metro-township matches, retained suppression codes and prevented automatic historical-boundary certification.
6. Replaced the ZIP 99.9% threshold with strict geometric containment for the boundary-review flag.
7. Preserved byte-original API response bodies and reconciled them against the existing assembled outputs. Corrected the download counter so successful normalization does not erase acquisition counts.

The original engineering tests were retained. Three targeted FHFA regression tests bring the total to 46. `audit_live_data.py` independently compares every selected housing, macro, FHFA and ACS estimate/MOE against the preserved raw data; it also verifies API paging completeness and geographic selection. Scripts for supporting-source retrieval, maps and per-series coverage are included.

## Unresolved acceptance criteria

| Issue | Evidence | Consequence / next step |
|---|---|---|
| Utah 2025 tax PDF original | Configured official URL returned HTTP 404 through Python; an official-domain alternative returned 403; browser download timed out. Web retrieval could render a 505-page PDF but did not provide original bytes. | Obtain the original PDF through a working publisher download or user-supplied original; record its retrieval provenance honestly, run extraction, reconcile all tax-area headings/totals and visually sample all five in-scope counties. |
| Tax extraction completeness | No original PDF exists locally. | No complete tax-area table or county totals certified. The four-row Morgan excerpt remains partial. |
| Parcel/address-to-tax-area crosswalk | State nomenclature page exposes a Tax Area Map and tax-area-data.zip; neither has been acquired and matched to the 2025 PDF and parcel addresses. | Property-specific tax use remains blocked. A city name is insufficient. |
| Exact southern and seam eligibility | Southern cutoff is a reproducible latitude approximation; official polygons have tiny seams; Springville intersects the approximation. | Review exact address/parcel rules before customer eligibility. Do not broaden to all Utah County. |
| Historical place identity | ACS 2020–2024 place boundaries can differ from current UGRC municipalities, including recently incorporated places. | Keep place estimates as reviewed candidates, not certified local eligibility or exact interchangeable spatial measures. |
| Public redistribution | Research download permission and attribution were reviewed; no blanket license to republish raw datasets was established. | Keep this as a private research handoff. Before a public customer-facing release, review source-specific redistribution requirements. |

## Attribution and measurement evidence

Official supporting documents and API schemas are preserved under `01_raw_data/source_documentation/`, with timestamps and hashes in `documentation_provenance.json`.

- Zillow Research: https://www.zillow.com/research/data/ and https://www.zillowgroup.com/developers/api/public-data/real-estate-metrics/ . Research downloads are offered for public use subject to terms and clear attribution. For aggregate derivative displays, the terms require source attribution on each page, including “Data Provided by Zillow Group.” Do not imply endorsement. Terms reviewed: https://www.zillow.com/corporate/terms-of-use/ .
- FHFA: https://www.fhfa.gov/data/hpi/datasets and the downloaded `hpi_specifications.xlsx`; definitions at https://www.fhfa.gov/faqs/hpi .
- Freddie Mac via FRED: https://fred.stlouisfed.org/series/MORTGAGE30US . Preserve source attribution and copyright notes before sharing.
- BLS via FRED: https://fred.stlouisfed.org/series/CPIAUCSL . Source attribution retained.
- Census: https://api.census.gov/data/2024/acs/acs5/profile ; full DP03/DP04 metadata snapshots retained.
- Utah UGRC/SGID: exact county, municipal and ZIP feature-service URLs and metadata in the provenance records. Boundaries are approximate administrative datasets, not legal surveys.
- Utah State Tax Commission: https://tax.utah.gov/propertytax/rates/area-rates/ and https://tax.utah.gov/propertytax/rates/nomenclature/ .

## Reproduce and continue

From `04_python_pipeline`, install the pinned-range requirements into a private virtual environment, then run:

```bash
python -m pytest -q
python -m northstar_data.cli --root ..
python audit_live_data.py
python build_series_coverage.py
python render_geographic_review.py
python verify_package.py --root ..
python create_archive.py --root .. --output ../../Northstar_Phase1_Phase2_Verified.zip
```

For new downloads, use `collect_with_evidence.py --root .. --only SOURCE_ID`. Add `--prompt-census` to enter the Census key with input echo disabled; it is held in the process environment and never saved. Do not refresh verified originals unnecessarily. The original ZIP and its historical handoff remain distinct from this result. The current status is this report plus `source_completion.csv` and `run_status.json`, not older statements in the inherited handoff.
