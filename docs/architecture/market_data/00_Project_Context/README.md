# 00 - Project context, evidence and scope

## Product intent

Northstar is a Utah-focused financial decision-support and housing-intelligence application, now explicitly covering all of Weber, Davis, Salt Lake and Morgan counties plus the northern Utah County corridor through the complete Provo area. Users will eventually create accounts, enter income/expenses/savings/debts/goals, compare financial scenarios, and use documented local/national market context where appropriate. The broader product aims to compare renting, buying, saving, investing, and debt decisions without implying any projected outcome is guaranteed.

The underlying README is descriptive of the overall product and its intended software architecture. The **newer user request** is authoritative for the specific Market-data implementation work in this archive.

## Selected stack

- React + TypeScript frontend.
- Django REST Framework backend.
- PostgreSQL persistent relational database.
- Python and Pandas in a separate offline pipeline for source acquisition, parsing, validation and analytical research; Django imports prepared artifacts and may later read forecasting results.
- Docker Compose for local development.
- One modular Django monolith, with Customer, Simulation, and Market-data logical domains.

## Confirmed versus unverified

### Confirmed from user statements and supplied PDF

- A customer-facing React interface prototype exists and its screenshots contain **example** data.
- Northstar's intended three logical domains are Customer, Simulation, and Market-data.
- The latest requirements assign raw acquisition/preparation to an independent Python pipeline; Django imports its normalized, validated outputs through a management command.
- PostgreSQL is the selected shared database; private customer records and public economic observations need separate logical ownership.
- Historical source data and any tested forecast must be distinguished from user-selected future assumptions.
- A specific four-region monthly ZHVI dataset has been analyzed; its quality counts are summarized below.
- The supplied project README explicitly said the final database schema was not yet designed when that README was authored.

### Not verified by the supplied PDF

- Whether a Django Market-data app already exists.
- Exact Django project root, current paths, module names, settings, and tests.
- Installed Django/DRF/PostgreSQL version and currently applied migrations.
- Whether Customer and Simulation models have been implemented.
- Docker Compose service names, mounts, volumes, or environment variable names.
- Whether the original CSV and the user's validation notebook are checked into the repository.
- Whether the existing application has endpoints, authentication, or financial calculations suitable for reuse.

**Phase 0 must inspect the real repository.** Do not present the proposed directory tree in later documents as established fact.

## Source families to support progressively

| Source | Measurement / role | Important caveat |
|---|---|---|
| Zillow ZHVI | Typical home-value history | Value estimate, not sale price or listing price |
| Zillow ZORI | Typical/market rent history | Not the user's lease; rent methodology must be identified |
| FHFA HPI | Housing-price index | Index points, not USD home values |
| FRED CPI | Consumer price index or sourced inflation series | Source series and geographic scope need explicit identity |
| Freddie Mac PMMS | Mortgage benchmark rate | Not an individualized lender quote |
| Census ACS | Household income and housing context | Survey estimate, geography, estimate period, margin of error where provided |
| Utah property tax | Property-tax information and assumptions | County/city/parcel applicability and effective dates vary |
| Utah employment / wages | Local economic context | Cannot predict an individual's personal wage |
| Other documented sources | Expand via adapter | Methodology, license, attribution and collection permissions required |

The initial DB/import contract must handle **all delivered validated prepared sources**; first end-to-end fixture is ZHVI. Source adapters for other feeds belong to the external pipeline and are not reproduced in Django.

## Pinned ZHVI dataset: analysis-derived baseline

The dataset used previously is described as:

`Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv`

Reported period: **2000-01-31 to 2026-09-30**, **321 months**.

| Region (Zillow metro label) | Available months | Leading missing | Internal missing | Trailing missing |
|---|---:|---:|---:|---:|
| Salt Lake City | 321 | 0 | 0 | 0 |
| Ogden | 321 | 0 | 0 | 0 |
| Provo | 317 | 4 | 0 | 0 |
| Logan | 260 | 61 | 0 | 0 |
| **Total** | **1,219** | **65** | **0** | **0** |

- 4 x 321 = 1,284 possible date-region cells.
- 1,284 - 65 = 1,219 populated cells.
- The user reports no duplicate regions/IDs, nonnumeric populated values, nonpositive populated values, infinite values, missing monthly date columns, or abnormal monthly changes under the earlier exploratory threshold.
- The precise threshold and original source CSV checksum must be recovered from the user's notebook/file (if available) before asserting bit-for-bit reproducibility.
- The above findings describe **this analyzed snapshot only**, not future Zillow releases.

## Geographic caution

Zillow metropolitan areas, municipalities, counties, ZIP codes and Census ZCTAs represent different geographic definitions and boundaries. Storing `Ogden` as a display name is insufficient. Use source geographic identity (for Zillow, source `RegionID` plus namespace and version metadata). Do **not** turn metro values into ZIP-specific claims or assume Zillow metros align with Census CBSA boundaries without a verified crosswalk.

## Explicit updated scope

### Customer-facing geography

- Include **all of Weber, Davis, Salt Lake and Morgan counties**.
- Include **northern Utah County through Provo**, including Lehi, American Fork, Pleasant Grove, Lindon, Orem, Provo and other officially approved areas in the corridor; **not all Utah County**.
- Use official boundaries and explicit geographic identity/coverage rules. Avoid automatic state or metro filters that claim a more specific geography than the underlying data support.
- Keep four historical metro research series (Salt Lake City, Ogden, Provo, Logan); Logan does not imply customer-facing Cache County coverage.

### Current backend work in scope

- Docker Compose foundation, persisted database/artifacts, migrations and repeatable local prepared-data sync at supported startup.
- Market-data tables, migrations, prepared bundle manifest verification, staging, revision tracking and atomic publication.
- Market-data query service used by Simulation and readable status/freshness metadata.
- PostgreSQL and Docker acceptance tests.

### External pipeline work, not duplicated in Django

- Live source downloads, API keys, permitted scraping, source-specific parsing, geographic filtering, raw source quality checks and prepared exports with real source reports. The separate GPT-6/Work workflow is already producing these.

### Still outside scope

- Full financial simulator, forecasting model training, customer-domain redesign, public frontend Housing Explorer implementation, brokerage/banking connections and extra infrastructure (ClickHouse, Kafka, Celery, microservices).

## Reference material

Source document supplied: `Northstar_README_GitHub_Links(2).pdf` (12 pages). See `../10_References_and_Traceability/README.md` for page/topic mapping. This archive does not contain the original CSV or existing source repository. It must never claim to have inspected them.
