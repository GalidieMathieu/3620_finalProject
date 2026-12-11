# Retained PostgreSQL market integration

## Geographic decision

The existing [266-series Zillow audit](zillow-mapping-audit.csv) remains the candidate inventory. A fresh check verified the SHA-256 hashes of the original Zillow city and ZIP CSVs, the held Zillow terms and metrics documentation, the UGRC municipality and approximate postal ZIP geometry, and the two FRED inputs against their local source manifests.

The Zillow originals confirm provider RegionIDs, labels, feature types, state, and county labels. They contain no geometry, UGRC key, or boundary vintage. The UGRC files and coverage rules describe separate geographic identities. Zillow's methodology describes its city and ZIP index series. It supplies no crosswalk for these held releases. [Zillow ZHVI methodology](https://www.zillow.com/research/zhvi-methodology/) · [Zillow ZHVI geographic tiers](https://www.zillow.com/research/zhvi-methodology-2019-deep/)

The audit reconciled all 266 series labels and RegionIDs to the four original CSVs (61 ZHVI city, 88 ZHVI ZIP, 45 ZORI city, and 72 ZORI ZIP). Of those, 170 have a label candidate against an approved UGRC display reference and 96 have a candidate against a reference requiring review.

| Held Zillow identity | UGRC candidate | Decision |
| --- | --- | --- |
| Provo city, RegionID 20071 | Municipality FIPS 62470 | The UGRC display reference is approved. A release-specific provider boundary or crosswalk still needs review. |
| Salt Lake City, RegionID 6909 | Municipality FIPS 67000 | Provider scope evidence and reference boundary review are both outstanding. |
| Lehi city, RegionID 50226 | Municipality FIPS 44320 | Provider scope evidence and reference boundary review are both outstanding. |
| ZIP label 84043, RegionID 94410 | Approximate postal ZIP 84043 | Provider ZIP scope and the approximate reference require review. |

Every pairing remains a candidate. A qualifying aggregate display link needs a provider document or versioned artifact that ties the exact Zillow RegionID and applicable vintage to the permitted UGRC scope, plus an effective approval for that scope. The review applies to area display. Address and parcel eligibility use independent evidence.

## Rights decisions

These records describe the proposed customer use and the evidence available for the actor who will approve the exact release. Operational activation requires the recorded decision, a validated release and provenance, and an eligible geography.

| Held source | Evidence and required review | Fallback |
| --- | --- | --- |
| Zillow ZHVI and ZORI | Zillow offers its research metrics under its terms with attribution. Its public terms distinguish particular aggregate derivatives from wider data display. The held originals are recorded for private retention. The exact public observations API, derived assumptions and forecast use need a release-specific rights determination and an attribution plan. Provider scope evidence is independently outstanding. [Zillow Real Estate Metrics](https://www.zillowgroup.com/developers/api/public-data/real-estate-metrics/) · [Zillow terms](https://www.zillow.com/corporate/terms-of-use/) | Enter the property price, rent and growth assumptions. |
| BLS CPIAUCSL via FRED | BLS publishes its material in the public domain, with stated exceptions and a request for attribution. The held copy came via FRED. A Northstar operator decision should identify that acquisition route, intended distribution and applicable FRED conditions, with BLS and FRED attribution. The isolated real-data exercise in the [publication decision log](PUBLICATION_DECISION_LOG.md) establishes the technical path. [BLS copyright](https://www.bls.gov/bls/linksite.htm) · [FRED terms](https://fred.stlouisfed.org/legal/) | Enter annual inflation explicitly. |
| Freddie Mac PMMS via FRED | The series carries a Freddie Mac copyright notice and records FRED's permission. The operator needs permission applicable to Northstar's intended use and a release-specific attribution decision. [PMMS provenance and copyright](https://fred.stlouisfed.org/series/MORTGAGE30US) · [FRED terms](https://fred.stlouisfed.org/legal/) | Use the user's mortgage quote or a stated scenario APR. |
| Census ACS five-year profiles | Regional income context uses the Census source and survey vintage. Scope is limited to supported county identities or reviewed exact place geography. Release approval and accurate series attribution remain required. [Census citation policy](https://www.census.gov/about/policies/citation.html) | Supply household income directly. |
| FHFA HPI metro | FHFA provides multiple index types and recommends attributing the specific index. The local B2 release is explicitly a research-metro product. The held metro geographies fall outside the customer-area publication path. [FHFA index methodology and citation](https://www.fhfa.gov/faqs/hpi) | Enter home price and growth assumptions. |
| HUD, Redfin, rental listings and the 37-city package | Held program, listing, or derived research sources retain their own terms and definitions. Customer use needs separate provenance, rights, comparability and geography review. The current approved B2 Simulation path has no corresponding product release. | Enter rent and operating expenses directly. |
| Other FRED and BLS series, investment benchmarks, taxes and spatial sources | Their retained releases and documented restrictions remain in effect. Separate instrument, property and benchmark use decisions are needed before extending the product scope. | Enter return, financing and property expenses explicitly. |

The [source inventory](market-capability-inventory.csv) and [prior rights and publication review](PUBLICATION_DECISION_LOG.md) record the retained release families, source links, and historical observations.


## Backup and migration record

The retained database was identified by container `northstar-foundation-test-db-1`, volume `northstar-foundation-test_database_test_data`, and database `northstar_integration`. Before backup it reported PostgreSQL 16.16, PostGIS 3.7.0, 38 applied migrations, 123 releases, 209,881 scalar observations, and zero active publications or publication events.

A read-only `pg_dump --format=custom --compress=3 --lock-wait-timeout=10s` made the full archive `northstar-retained-before-0013-0005-20261129-162718.dump`. It is stored in the local, Git-ignored `.cache/backups/` directory. The size is 979,660,362 bytes. `pg_restore --list` reported 762 catalog entries. The SHA-256 was independently verified.

```text
d607f88ca3c26e0561ecff16446712293247ca6e95154240e226ae3a221e448d
```

The restore was directed at a disposable container with no host ports. Its first setup attempt hit an existing `topology` schema created by PostGIS image initialization. The archive was replayed into a fresh database created from `template0` to let the archive recreate PostGIS and its schema. The retained database was separate from both attempts.

**PASS**. Full `pg_restore --exit-on-error --jobs=2 --no-owner --no-privileges` completed, including spatial indexes and constraints. The restored database reported PostGIS 3.7.0, 38 migrations, 123 releases, 209,881 scalar observations, 3,519,788 spatial features, and zero active publications.

**PASS**. The restored and retained database plans each contained only `market_data.0013_release_use_decisions` and `simulation.0005_run_result_snapshot`. Both passed `migrate --noinput` and `migrate --check`. On the retained target, SQL confirmed the two migration records, the `simulation_run.result_snapshot` JSONB column and the `md_use_append_only` trigger. Immediately after the migration, there were 123 releases, 209,881 observations, and zero publications and use decisions.

## Independent verification

- **PASS**. Final Django/PostGIS regression ran all 166 tests in 210.917 seconds with `docker compose -p northstar-simulation-verification -f compose.database-test.yaml run --rm backend python manage.py test --noinput`. The earlier 165-test run also passed before the additional GEOID regression. The two deliberate importer-failure messages were synthetic rollback test output.
- **PASS**. The same isolated project reported no changes for `python manage.py makemigrations --check --dry-run`.
- **PASS**. The private isolated actual-CPI verification used `product_fred_cpiaucsl`, fingerprint `820d4991abb62ad2f933cacc39d0d9bb0b448e4a078d612e11c1b121a9daf302`. It exercised historical analysis, a 2.791753% derived annual inflation assumption, authenticated month-1 versus month-19 purchases on illustrative household and housing inputs, three purchase dates, and exact sealed replay. CPI is the only actual market input in that test. The October 2025 CPI gap still makes the latest held forecasting window ineligible. The prior contiguous window reproduced the baseline diagnostics in the [publication decision log](PUBLICATION_DECISION_LOG.md).
- **BLOCKED / NOT RUN**. Actual approved Utah Zillow history, derived growth, and an approved buy-now versus buy-later integration. The released provider geography and applicable product-use permission are still missing.

## Retained staging and fallback

**PASS**. The restored copy and retained database each staged eight validated releases using the existing B2 `synchronize(..., dataset_code=..., product_candidate=True)` path. This is the service called by `market_sync_prepared --dataset <code> --product-candidate`. Source bytes came from the existing compatibility bundle. The retained database has 54,543 observations across the eight separate prepared releases. Its 209,881 canonical scalar observations and 123 canonical releases are still present. PostgreSQL reported zero active publications, zero publication events, zero use decisions, and zero geography relations.

The [release review drafts](retained-release-review.json) identify each staged release, exact fingerprint, manifest hash, observation coverage, original artifact digest, and pending review requirements. The recorded source URLs omit queries and fragments.

The live ACS four-county precheck exposed a mismatch between the existing five-digit FIPS allowlist and Census's fully qualified `0500000US` county IDs. The lookup now recognizes that exact Census county prefix before testing the same four FIPS codes. The scope still excludes all of Utah County, Cache County, and non-county codes. The stored provider ID remains available for provenance. This correction provides no Zillow-to-UGRC link or product approval. [U.S. Census geographic identifiers](https://www.census.gov/programs-surveys/geography/guidance/geo-identifiers.html)

**PASS**. The retained read-only recheck passed the technical publication prechecks for CPI, PMMS, and the four-county ACS release. The four Zillow releases and the ACS places release still lack reviewed display geography. All eight releases await a recorded use decision.

**PASS**. A read-only retained API view smoke test asked for Provo ZHVI using staged series `1152913953949821958` and Zillow RegionID `20071`. The market service returned unavailable. The two otherwise identical illustrative scenarios used the explicitly submitted 3% annual home growth rate with `manual_fallback` provenance. A 36-month buy-now run purchased in month 1 and ended at $120,173.29. The buy-later run purchased in month 19 and ended at $110,347.18. These illustrative results use manual assumptions and a synthetic household.

## Readiness matrix

| Capability | Status | Evidence or required input |
| --- | --- | --- |
| Full pre-migration backup and restore | IMPLEMENTED_AND_TESTED | Checksum matched and full restore completed in isolation. |
| Retained Market Data 0013 and Simulation 0005 | IMPLEMENTED_AND_TESTED | Applied after restored-copy rehearsal. Retained migration check passed. |
| Staged releases and release-specific review records | IMPLEMENTED_AND_TESTED | Eight validated candidates with source artifact provenance and pending draft reviews. |
| Exact Zillow-to-UGRC aggregate display mapping | BLOCKED_BY_DATA | Needs provider scope and boundary vintage evidence for the exact series and an effective reviewed mapping. |
| Customer publication | BLOCKED_BY_AUTHORIZATION | Needs release-specific entitled use and recorded approval. Zillow also has a geographic gate. |
| Approved real Utah housing comparison | BLOCKED_BY_DATA | No qualifying series in the retained database. The publication gate applies independently. |
| Archived real CPI analysis, assumption, API comparison and sealed replay | IMPLEMENTED_AND_TESTED | Passed in the private isolated verification database. |
| Retained API fallback and typed provenance | IMPLEMENTED_AND_TESTED | Provo candidate unavailable and manual purchase timing comparison passed. |
