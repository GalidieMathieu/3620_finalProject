> Historical input document. Current executed results, schema corrections and remaining issues are in `05_documentation/FINAL_SOURCE_REPORT.md` and `03_quality_reports/source_completion.csv`.

# Required source schemas and semantic guardrails

All examples below describe **expected source conventions** based on publisher documentation and tested adapters. They are *not claims about live files downloaded into this environment*. After the first official download, compare each input's actual header with these contracts.

| Source | Expected identity and time columns | Source measurement | Gate |
|---|---|---|---|
| Zillow ZHVI Metro/City/ZIP | `RegionID`, `RegionName`, one column per `YYYY-MM-DD` month-end; city file has UT state indicator | Typical modeled middle-tier home value, USD, smoothed/SA | Reject invalid month-end, duplicate IDs, unverified city/ZIP scope |
| Zillow ZORI Metro/City/ZIP | Same Zillow identity/date shape | Typical observed rent, USD/month, smoothed | Keep rent measure separate from ACS median gross rent |
| FRED `MORTGAGE30US` | `DATE` or `observation_date` + **exact** `MORTGAGE30US` | Weekly US 30-year fixed mortgage rate, **percent** | Reject unexpected series/duplicate dates/impossible values |
| FRED `CPIAUCSL` | `DATE` or `observation_date` + **exact** `CPIAUCSL` | Monthly SA CPI-U, 1982–84=100 | Not an inflation rate; preserve index units |
| FHFA state/metro HPI | Year, quarter, geographic identity, non-SA HPI index | Quarterly FHFA all-transactions house-price index | Confirm exact publisher layout and base period; never equate index to dollars |
| Census 2024 ACS 5-year profile | `NAME`, state+county/place ID, six selected `DPxx_...E` estimates and matching `M` margins | 2020–2024 five-year estimates in 2024 dollars or housing units | 29 counties/complete places sanity, 90% MOEs, suppressed sentinels, review Census place identity |
| UGRC county/municipal/ZIP | ArcGIS polygon features, authoritative `NAME`, county `FIPS_STR`, ZIP code field | Official administrative polygons, approximate ZIP polygons | No incorrect name/FIPS, duplicate feature or missing IDs; review border |
| Utah 2025 tax-area PDF | County section, tax-area identifier, auditor-certified/proposed/final adopted decimals | Fraction of taxable value, 2025 tax year | Compare *entire* PDF extraction to printed pages; requires actual property tax-area mapping |

ACS profile variable IDs have been cross-checked against the Census 2024 `acs/acs5/profile` metadata:

- `DP03_0062E/M`: median household income and its MOE, in 2024 inflation-adjusted dollars.
- `DP04_0089E/M`: median owner-occupied home value and MOE, USD.
- `DP04_0134E/M`: median gross monthly rent and MOE, USD/month.
- `DP04_0001E/M`, `DP04_0002E/M`, `DP04_0003E/M`: total, occupied and vacant housing unit estimates and MOEs.

Official ACS variable documentation: https://api.census.gov/data/2024/acs/acs5/profile/variables.html .

Official Zillow Research definitions: https://www.zillow.com/research/data/ . Official FHFA layouts: https://www.fhfa.gov/data/hpi/datasets . Official ZIP polygon caveats: https://gis.utah.gov/products/sgid/boundaries/zip-codes/ .

**Never alter a source's unit, time scale, vintage, geography or metric to fit a convenient universal table.** Preserve original-source fields and distinct normalized columns whenever ambiguity exists.
