# Market data publication and Utah eligibility decision log

## Retained database audit

The retained `northstar_integration` volume was inspected using PostgreSQL read-only sessions. PostGIS was 3.7.0. The database had 38 applied Django migrations, Market Data through 0012 and Simulation through 0004. The retained `simulation_run` table lacks the column from Simulation 0005. The publication trigger's live function explicitly rejects `northstar-table-files/v1` releases.

| Live check | Result |
| --- | --- |
| Observations and publications | 209,881 scalar observations, zero active publication pointers, zero publication events |
| Canonical release disposition | 79 validated research-only with publication approval false, 44 pending with publication approval false |
| Version | `northstar-table-files/v1`, preparation `northstar-schema-files/1.0.0` |
| Dataset-level controls | Canonical Zillow, CPI, and PMMS datasets retain `file_export_only`, `publication_approved=false`, and rights metadata |
| Provenance | Retained ZHVI city, CPI and PMMS releases each have a linked original source artifact with URL and retrieval date, plus manifest and prepared and quality artifacts |
| Geographic controls | 56 approved and 13 conditional UGRC municipal rules, 49 approved and 52 conditional approximate postal rules, zero stored geography relations |

The separate B2 bundle uses a different contract. The retained original dataset code also has a scope metadata conflict with the B2 import validator. The new product-candidate path stages eligible B2 data under a distinct `product_<provider_dataset_code>` identity. It retains the provider code in API provenance and uses the existing provider file, validation checks and artifact links. For an existing `source_defined` metric, product staging requires the exact policy metric code and unit plus an existing prepared definition artifact referenced by the canonical metric metadata. The retained ZHVI, ZORI, CPI, and PMMS metadata contain these artifacts. The canonical dataset and research release remain sealed.

## Operator workflow

1. Apply Market Data 0013 and Simulation 0005 in the target under its normal migration procedure. These migrations were exercised in the isolated verification database.
2. With the held B2 mount, stage the selected provider dataset with this command.

   ```bash
   docker compose --profile ops run --rm market-sync python manage.py market_sync_prepared --root /imports --dataset PROVIDER_DATASET_CODE --product-candidate
   ```

3. Review the exact staged release ID and fingerprint, original artifact URLs and manifest, the intended API observation display, derived calculations and offline forecast use, and the attribution conditions. The reviewed command checks the immutable release, verified manifest linkage, source artifact, allowed scope and at least one supported observed series with approved display geography. A reviewer supplies the actual decision evidence and customer-visible attribution. The reference can identify an internal review record. The API exposes the decision ID and attribution.
4. Run a preview with the verified values, then add `--apply` for the authorized decision.

   ```bash
   docker compose exec api python manage.py market_publish_reviewed approve RELEASE_ID \
     --fingerprint EXACT_RELEASE_FINGERPRINT --reviewer REVIEWER_ID \
     --evidence-reference RIGHTS_REVIEW_RECORD --attribution 'REQUIRED ATTRIBUTION'
   ```

5. Use the same command with `revoke` and its own review record to withdraw access. Approval and activation commit together. Approval decisions are append-only under a PostgreSQL trigger. Repeating identical decisions is idempotent. Revocation blocks new reads, forecasts, and copied calculations, including historical-as-of requests. Original owner-scoped sealed results replay as issued.

Default Compose startup excludes both import jobs. Optional startup sync stages files. The explicit legacy importer `--publish` remains compatible for former B2 internal pointers. Those pointers alone confer zero customer use. Explicit legacy release metadata with boolean true is honored subject to restriction, scope, and revocation checks. A governed product candidate needs approval before activation. Replacement of an active customer-approved release requires approval for the replacement.

## Actual Zillow series and geographic review

[zillow-mapping-audit.csv](zillow-mapping-audit.csv) inventories all 266 observed retained Zillow city and ZIP series by exact series and provider geography ID, release fingerprint, observation dates, count, and candidate UGRC identity. There are 90 city and 80 ZIP candidates with an approved reference display rule but missing provider boundary evidence. A further 16 city and 80 ZIP candidates require reference review. The provider boundary version is recorded as unknown. Matching labels identify candidates for review.

| Example | Zillow RegionID | Candidate UGRC code | Decision |
| --- | --- | --- | --- |
| Salt Lake City | 6909 | 67000 | Reference and source scope review |
| Lehi | 50226 | 44320 | Reference and source scope review |
| Provo | 20071 | 62470 | Approved UGRC display reference. Exact provider scope review needed |
| Postal label 84043 | 94410 | 84043 | Approximate ZIP reference and source scope review |

A qualifying bridge requires a sealed validated relations release, reviewed `customer_display_scope` evidence against exact provider and UGRC identities, and a current approved UGRC rule. Review is limited to Weber, Davis, Salt Lake and Morgan counties and eligible northern Utah County through Provo. The service requires one effective reviewed relation. This bridge enables aggregate area display. Parcel and address determinations have their own evidence and eligibility state. No actual Zillow bridge qualified in the audit.

## Source-by-source readiness

| Source or series | Decision and evidence |
| --- | --- |
| Zillow ZHVI and ZORI city/ZIP | Both need exact geographic review and a release-specific rights review for the precise observations API, derived output and forecast use. Zillow describes research data access with attribution and subject to its terms. The general aggregate-derivative provision has specific coverage and attribution conditions. [Zillow Research data](https://www.zillow.com/research/data/) · [Zillow Real Estate Metrics](https://www.zillowgroup.com/developers/api/public-data/real-estate-metrics/) · [Zillow terms](https://www.zillow.com/corporate/terms-of-use/) |
| Zillow and FHFA metro | Legacy metro research scope. Logan, Ogden, Salt Lake City and Provo metro histories remain research context. Customer area display depends on exact supported geography. |
| BLS CPIAUCSL via FRED | BLS identifies its published CPI material as public-domain material and requests attribution. FRED includes use and attribution terms. Actual held CPI passed a private isolated verification using a separate B2 candidate and recorded test-only review. A production activation requires the operator's release-specific review and decision. [BLS copyright policy](https://www.bls.gov/bls/linksite.htm) · [FRED terms](https://fred.stlouisfed.org/legal/) · [CPI series](https://fred.stlouisfed.org/series/CPIAUCSL) |
| Freddie Mac PMMS via FRED | The source notes identify Freddie Mac copyright and permission for FRED's republication. Further use requires applicable Freddie Mac authorization and attribution. Retained coverage is April 1971 through November 5, 2026. [PMMS series and copyright notice](https://fred.stlouisfed.org/series/MORTGAGE30US) · [FRED third-party copyright terms](https://fred.stlouisfed.org/legal/) |
| Census ACS | Regional survey context. A reviewed applicable B2 release and exact approved geography are required. Household fact inputs remain explicit. |
| Redfin, HUD, manual records and local rents | Retained research inputs and heterogeneous definitions. A customer release requires source-use, comparability and geographic review. |
| BLS labor and other FRED macro indicators | Canonical research releases. Current customer query types cover CPI and PMMS. |
| Kenneth French, Treasury, Alpha Vantage and Damodaran | Retained research proxies or source/instrument references. Customer financial plans use explicit return assumptions. |
| Utah tax, insurance, UGRC, parcels and FEMA | Source and spatial evidence with separate property approvals. Cash-flow inputs use user-supplied property costs. |
| SBA and unknown-origin material | Evidence only. Customer use needs source identification and a supported product use case. |

See [the full retained scalar inventory](market-capability-inventory.csv) and [the earlier dataset utilization report](DATASET_UTILIZATION.md) for counts and definitions across all held sources.

## Actual CPI verification and forecast

The isolated command ran the B2 validator on the existing local CPI file. It staged 956 actual BLS observations and used the separately reviewed release in a private test. The private dataset was `product_fred_cpiaucsl`, release and series ID 2, preparation `northstar-offline-export/1.0.0`, fingerprint `820d4991abb62ad2f933cacc39d0d9bb0b448e4a078d612e11c1b121a9daf302`. The authenticated API compared a buy-now plan and a month-19 purchase with the same household inputs, tested purchase months 1, 10 and 19, and matched the saved replay to the original preview. The illustrative ending net worth values were $108,809.39 and $104,945.27, respectively. The home price and financing inputs were synthetic. The CPI historical annual inflation assumption was 2.791753%, based on the eligible contiguous annual windows from December 2016 through September 2025. The last actual CPI observation was September 1, 2026.

The full window from January 2006 through September 2026 contains an October 2025 gap. The recent contiguous tail fell below the evaluator's minimum. The earlier January 2006 through September 2025 window allowed retrospective evaluation on the held revised snapshot. It used 126 validation and 52 holdout origins. The selected model was historical growth for all horizons.

| Horizon | Selected holdout MAE, CPI index points | Last-value MAE |
| --- | ---: | ---: |
| 3 months | 1.8283 | 3.3664 |
| 6 months | 3.5263 | 6.7741 |
| 12 months | 7.1288 | 13.3855 |

Holdout scores control the acceptance gate and are diagnostic. The archived forecast origin is too old for a current calculation. The latest gap remains explicit, and no prediction interval was estimated. The separate synthetic forecast integration proves that a short forecast stops at its supported horizon and the manual planning rate resumes.

## Executed checks

The isolated Docker project was `northstar-simulation-verification` with `compose.database-test.yaml`. The retained PostgreSQL instance was opened for read-only audit and returned to its original stopped state.

| Check | Result |
| --- | --- |
| Retained `psql` with `default_transaction_read_only=on` | **PASS** for the migration, schema, trigger, release state, source provenance, coverage and actual observation audit |
| Isolated `python manage.py migrate --noinput` | **PASS**. Applied Market Data 0013 and Simulation 0005 |
| Isolated `python manage.py makemigrations --check --dry-run` | **PASS**. No changes detected |
| Isolated `python manage.py market_sync_prepared --root /workspace/market_import_drop --dataset fred_cpiaucsl --product-candidate` | **PASS**. Staged the actual 956 held observations under the separate product identity |
| Isolated `market_publish_reviewed`, `market_evaluate_forecast`, and authenticated APIClient under `manage.py shell` | **PASS** for private CPI activation, archived-window forecasting, actual CPI provenance, comparison, timing and sealed replay. Latest-window model returned insufficient data as expected |
| Pure calculation and analytics | **PASS**. 26 tests using `PYTHONPATH=backend` and `python -m unittest apps.simulation.tests.test_engine apps.simulation.tests.test_extended_engine apps.market_data.tests.test_analytics` |
| Isolated Django/PostGIS regressions | **PASS**. All 165 tests in 152.9 seconds with `python manage.py test --noinput`, including authorization and CSRF. The 10 focused staging, authorization, geography and replay checks passed before full discovery |
| Docker profile separation | **PASS**. `docker compose config --services` showed db, migrate, api and frontend. `--profile canonical-data --profile ops` exposed the two import jobs explicitly |
| Startup script syntax | **PASS**. PowerShell parser and Bash `-n` accepted their respective startup scripts |
| Main-stack deployment and retained migration | **NOT RUN**. The isolated environment exercised deployment migrations and request authorization |
| Retained customer CPI publication, real Utah ZHVI/ZORI and PMMS | **NOT RUN / BLOCKED**. Review decisions for those customer uses are outstanding. Actual Zillow source geography still lacks a reviewed bridge |
| Intermediate full-suite runs | **FAIL**, corrected. The schema inventory assertions expected 29 Market Data models and needed to include the append-only governance table. A separate run loaded the command and synchronizer from different edit states. The final run used a stable checkout |

A four-strategy, 2,400-row pure engine measurement with 30 loans and 20 goals per strategy took 1.346 seconds and peaked at 100.9 MiB of traced Python allocations. The isolated PostgreSQL memory sample was 71.13 MiB during verification. These observations exclude retained-volume workloads and production HTTP load testing. Public history windows remain capped at 30 years and discovery examines up to 100 candidates per page. Snapshot lookups reuse the permission result per dataset in discovery.

## Readiness matrix

| Capability | State | Evidence or unblock requirement |
| --- | --- | --- |
| Read-only retained PostgreSQL audit | IMPLEMENTED_AND_TESTED | Live counts, migration list, source metadata and PostgreSQL guard confirmed |
| Staging a separate product candidate | IMPLEMENTED_AND_TESTED | Actual B2 CPI stage in isolation and regression for coexistence with a restricted canonical catalog |
| Auditable approval, historically scoped reads and current revocation | IMPLEMENTED_AND_TESTED | Append-only decisions, actual CPI approval in isolation, synthetic deny/allow/history/revocation checks |
| Reviewed geographic bridge and alternate geography selection | IMPLEMENTED_AND_TESTED | Synthetic reviewed linkage and exact selection, separate property status |
| Actual Zillow area mapping | BLOCKED_BY_DATA | Exact provider scope evidence and reviewed relations required |
| Zillow ZHVI/ZORI product release and real Utah comparison | BLOCKED_BY_AUTHORIZATION | Confirm full intended source use and recorded release approval, plus geographic evidence |
| Actual CPI indicator, assumption, comparison, and sealed replay in private test | IMPLEMENTED_AND_TESTED | Held CPI release and source provenance recorded above |
| Customer CPI and PMMS publication | BLOCKED_BY_AUTHORIZATION | Release-specific customer review required. PMMS also needs applicable third-party permission |
| Archived CPI forecast diagnostics | IMPLEMENTED_AND_TESTED | Held revised CPI window through September 2025 and baseline comparison |
| Forecast on the latest held CPI window | BLOCKED_BY_DATA | October 2025 gap leaves too few recent contiguous observations |
| Manual fallback and short-term transition to planning rates | IMPLEMENTED_AND_TESTED | Existing engine and synthetic forecast application test |
| Deployment to the retained target | IMPLEMENTED_NOT_VERIFIED | Migrations and Docker profiles tested in isolation, retained target used for read-only audit |
| New frontend and Customer settings | NOT_IMPLEMENTED | Existing scope |
