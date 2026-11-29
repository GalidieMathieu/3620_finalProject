# Dataset utilization and publication audit

The November 29 implementation inspected the retained PostgreSQL database in read-only transactions. The retained database is `northstar_integration` with PostGIS 3.7.0. It has 38 original Django migrations, including Market-data through 0012 and Simulation through 0004. The new Simulation migration was tested in isolation.

The 24 canonical input tables reconcile to 6,669,881 input rows plus 140 supplemental artifacts and 364 supplemental release-artifact links. There are 209,881 scalar observations, 56,009 series, 131 metric definitions, 123 datasets, and 18 sources. Every observed series and release belongs to the same dataset. The observation and publication-event indexes support bounded series/date and dataset/time reads. The retained data includes 36 spatial layers and 3,519,788 spatial features, including original, linearized, assembled and reprojected representations. Runtime projection queries use the scalar series and their eligibility metadata.

## Release status and geographic eligibility

- 79 validated releases carry `usage_restriction=research_only` and `publication_approved=false`. The canonical importer sets those values intentionally after verifying attestation.
- 44 pending evidence-only releases also carry `publication_approved=false`. The database has zero active publication pointers and zero publication events. The retained database audit used read-only transactions.
- The separate B2 compatibility manifest carries prepared-file validation and scope labels. The manifest records preparation status. Release-level publication and usage approval for the retained database require separate evidence.
- The 170 geographic rules include 56 approved municipal identities and 49 approved postal identities. The other 65 require review. Property-specific approval count for address/parcel matches is zero.
- Zillow has 106 city, 160 ZIP, and eight metro series. The city and ZIP series use Zillow namespaces. The 105 approved municipal and ZIP identities use UGRC namespaces. There are zero direct approved rule matches on the exact Zillow identities and zero stored geographic relations. A reviewed mapping or explicitly approved exact-source geography rule is an independent prerequisite for those local series.

The [live scalar inventory](market-capability-inventory.csv) includes all 391 source/dataset/metric/frequency/adjustment/geography groups and accounts for every scalar row. The inventory gives the observed first and last dates and counts. The gaps column sums missing weekly, monthly, quarterly or annual calendar periods within each individual series and release. Blank gaps indicate a nonregular cadence. Counts measure retained observations. Every group's customer-usable count is zero in the audited publication state.

## Eligible use by source family

| Source or family | Retained evidence and how the backend uses it |
| --- | --- |
| Zillow ZHVI and ZORI | 51,956 observations across monthly city, ZIP and metro variants. Eligible local ZHVI and ZORI could supply history, growth assumptions and short forecast inputs after both gates above clear. Typical home value and observed market rent describe segments. The household still supplies property price and current lease rent. Metro research fixtures remain outside supported customer geography. |
| FHFA | 728 quarterly observations across four metro series. The metric is a 1995Q1-based all-transactions HPI. The query layer recognizes the index and keeps its units. The retained metro series are research-only. Its measured grain is a quarterly index. |
| FRED | 5,921 observations across CPI-U, Freddie Mac PMMS and a recession indicator. Eligible CPI-U supports historical inflation and CPI deflation. Eligible PMMS is a weekly national percent benchmark. PMMS remains context and future contract APR comes from the user. The recession indicator remains research context. |
| Census ACS | 3,810 scalar estimates across ACS definitions, with the 2024 reference date representing a multi-year survey. Eligible median income is regional context, with margin of error where supplied. Household take-home and underwriting inputs come from the user. |
| HUD, local rental evidence and manual city package | HUD has 410 fiscal-year policy and income reference observations. The separate manual package has 496 observations. The household supplies an actual rent, plus property type and operating assumptions for rental scenarios. The program values and manually recorded samples remain research evidence. |
| Redfin | 93,164 observations covering different housing measures, place types and adjustments. The distinct sales, listing, monthly and four-week series remain research evidence. |
| BLS | 1,188 state and county labor observations. They remain research evidence. The income interruption event is a hypothetical user assumption. |
| Kenneth French and instrument reference | 1,638 scalar benchmark proxy observations and separate instrument-series metadata. The factor and proxy returns describe research universes. The calculation engine accepts explicit returns, weights, fees, and tax drag. |
| Treasury, individual securities and Damodaran | Treasury and Alpha Vantage are represented in the retained catalog without scalar histories in the live aggregate. Quarantined or unapproved investment material is outside calculations. Cash, fixed-income, equity and REIT proxy returns come from scenario inputs. |
| Unknown-origin datasets | 50,342 observations. Unestablished provenance precludes customer use. |
| Utah insurance, Utah tax, GIS, parcels and FEMA | 228 insurance example observations and separately retained tax, relationship, and spatial facts. Insurance figures describe stated examples. Address-level matching requires separate reviewed evidence. Exact tax, assessments, insurance and rental eligibility require external facts or explicit user inputs. The engine uses explicit property expenses. |
| SBA and other evidence-only records | These sources remain evidence-only under the existing data contracts. |

The live ORM smoke test found actual imported Utah city ZHVI and national CPI. Both returned `no_eligible_publication`. Synthetic approved fixtures exercised retrieval, historical assumptions, backtesting, projection, comparisons and replay. Real-data modelling remains blocked at the publication and geographic eligibility gates.
