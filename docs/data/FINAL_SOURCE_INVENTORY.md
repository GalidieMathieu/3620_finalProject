# Final source inventory — 2026-11-14

The pre-move inventory contains **5,104 files**, each with original path/name/format, size/SHA256, filesystem timestamp, recorded origin/URL/date/status and final disposition. See `CONSOLIDATION_INVENTORY_BEFORE.csv`, `DATA_RELOCATION_MANIFEST.csv` and `NON_DATA_EXCLUSIONS.csv`. Environment/cache exclusions are separately classified; fixtures are not publisher data.

**1,027 unique raw files/response content objects across 29 origins** are preserved. These are not 1,027 independent statistical datasets. All retained originals and all earlier D1/D2/V4/pilot/manual/legacy acquisitions were reconciled, including older files absent from V4. No latest-release completeness assumption was used.

| Source | Unique raw objects | Origin |
|---|---:|---|
| [alpha-vantage](../../data/raw/alpha-vantage/README.md) | 4 | Alpha Vantage |
| [blackrock](../../data/raw/blackrock/README.md) | 2 | BlackRock |
| [bls](../../data/raw/bls/README.md) | 12 | US Bureau of Labor Statistics |
| [budget-leases](../../data/raw/budget-leases/README.md) | 2 | Budget Leases |
| [census](../../data/raw/census/README.md) | 15 | US Census Bureau |
| [damodaran](../../data/raw/damodaran/README.md) | 1 | Aswath Damodaran, NYU Stern |
| [equity-real-estate](../../data/raw/equity-real-estate/README.md) | 2 | Equity Real Estate (origin label from local receipts) |
| [fema](../../data/raw/fema/README.md) | 2 | Federal Emergency Management Agency |
| [fhfa](../../data/raw/fhfa/README.md) | 7 | Federal Housing Finance Agency |
| [fred](../../data/raw/fred/README.md) | 4 | Federal Reserve Bank of St. Louis / underlying series publishers |
| [homeriver](../../data/raw/homeriver/README.md) | 4 | Homeriver (origin label from local receipts) |
| [hud](../../data/raw/hud/README.md) | 43 | US Department of Housing and Urban Development |
| [kenneth-french](../../data/raw/kenneth-french/README.md) | 2 | Kenneth R. French Data Library |
| [manual-37-city-package](../../data/raw/manual-37-city-package/README.md) | 19 | User-supplied/manual transcription package; NOT original publisher downloads |
| [manual-morgan-excerpt](../../data/raw/manual-morgan-excerpt/README.md) | 1 | Historical manually transcribed Morgan tax excerpt; NOT full official PDF |
| [maxx-property-management](../../data/raw/maxx-property-management/README.md) | 3 | Maxx Property Management (origin label from local receipts) |
| [redfin](../../data/raw/redfin/README.md) | 5 | Redfin Data Center |
| [rentalsource](../../data/raw/rentalsource/README.md) | 66 | Rentalsource (origin label from local receipts) |
| [sba](../../data/raw/sba/README.md) | 6 | US Small Business Administration |
| [treasury](../../data/raw/treasury/README.md) | 6 | US Department of the Treasury |
| [unknown-origin](../../data/raw/unknown-origin/README.md) | 21 | Unknown; provenance not established locally |
| [utah-gis](../../data/raw/utah-gis/README.md) | 749 | Utah Geospatial Resource Center / identified county services |
| [utah-insurance](../../data/raw/utah-insurance/README.md) | 2 | Utah Insurance (origin label from local receipts) |
| [utah-property-solutions](../../data/raw/utah-property-solutions/README.md) | 1 | Utah Property Solutions (origin label from local receipts) |
| [utah-tax](../../data/raw/utah-tax/README.md) | 7 | Utah State Tax Commission |
| [vesta-property-management](../../data/raw/vesta-property-management/README.md) | 3 | Vesta Property Management (origin label from local receipts) |
| [vision-real-estate](../../data/raw/vision-real-estate/README.md) | 2 | Vision Real Estate (origin label from local receipts) |
| [wolfnest](../../data/raw/wolfnest/README.md) | 27 | Wolfnest (origin label from local receipts) |
| [zillow](../../data/raw/zillow/README.md) | 9 | Zillow Research |

Zillow, ACS/PUMS, FRED/Treasury, HUD, manager/platform listings, the manual 37-city package, Redfin/FHFA, county GIS/parcels, complete Utah tax sources, financial histories and prior research are accounted for. Completed transformations were reused. Four manual monthly marginal tables were projected separately; overlapping HUD/percentile subsets were retained without double-counting observations. Native unsupported fact grains remain research artifacts; their bytes have canonical homes and their source/prepared hashes are preserved in lineage.

Disposition: **PASS**; 5,104 original files resolve to hash-verified final bytes; missing/mismatched files: 0. Frozen compatibility bundle files are intentionally preserved, not new acquisitions. Native error responses, Damodaran discrepancies, garage-category entries and unsafe geographic joins retain restrictions.
