# Northstar — Phase 1–2 data pipeline integration audit

**Audit date:** 2026-11-08 (file timestamps extend into 2026-11-09 UTC)  
**Inputs reviewed:** `Northstar_Phase1_Phase2_Verified.zip`, `Northstar_Source_Report.md`, and `Northstar_Market_Data_Architecture_Revised.zip`.  
**Incoming ZIP SHA-256:** `361a0a0e5a87cbfbec039d3de6bd629e0d588995adeccca992f16eb100fef6ce`.

## Executive verdict

**Useful and substantially verified Phase 1–2 research data: YES.**  
**Directly compatible with the Django importer specified in the revised architecture: NO.**  
**Complete property-specific rent-versus-buy inputs: NO.**  
**Ready to begin backend/importer development with fixtures: YES.**

This is a correctly labeled **partial data release**, not a production-ready application dataset. The largest immediate integration issue is a mismatch between the delivered manifest/observation CSVs and the agreed `northstar-prepared-data/v1` / `market-observations/v1` contracts.

## Checks actually performed in this audit

- Opened the uploaded ZIP: 136 members, CRC check passed and no archive traversal paths found.
- Extracted it and ran `python -m pytest -q` from `04_python_pipeline/`: **46 passed**.
- Compared the ZIP manifest against the **actual JSON Schema** in the revised architecture using a Draft 2020-12 validator: **FAILED**. It lacks required `contract_version`, `generated_at`, and `datasets` keys and uses a distinct file-integrity manifest structure.
- Compared actual CSV headers against `12_Prepared_Data_Contract/observations.columns.txt`: **INCOMPATIBLE**. Actual exports use `source_id`, `geo_id`, `date`, `metric`, `time_frequency` etc. They lack required `source_code`, `dataset_code`, `series_key`, `geography_namespace`, `reference_date`, `observation_metadata_json` and other fields.
- Recounted statistical data: **71,501** rows, **57,181** nonmissing `value` cells, **14,320** missing `value` cells. The 12 published numerical preparation CSVs include explicit missing-value rows; the Django contract requires **nonmissing numerical rows only**, and missingness in QA reports.
- Independently checked per-series recent coverage. Zillow ZORI city data contains **10 of 45** city series with fewer than 12 valid months; ZIP data contains **13 of 72** series with fewer than 12 valid months (**17** have fewer than 24). Therefore not every market can support a full-year growth calculation or robust trend estimate, despite having a current final observation.
- Inspected approved geographies: **69 municipality candidates**, **56** with `customer_allowed=True`, **13** marked for review. The 13 include **Salt Lake City, Lehi and Draper**. There are **101 ZIP candidates**, of which **52** require boundary review.
- Independently calculated month-on-month changes >15% for all six Zillow historical CSV exports: **zero**. This does not establish real-world price accuracy.
- Attempted the full verifier / independent raw-data audit / series-coverage command chain; it did not complete within the execution limit. **Do not count this attempted rerun as passed.** The ZIP contains the producing team's own recorded independent reconciliation results, which were inspected but not fully rerun here.

## Severity-ranked findings

### P0 — Must resolve before automatic database publication

1. **Import contract mismatch.** The shipped `manifest.json` is a complete-files integrity manifest rather than the architecture's publisher manifest. Generate an additional import-ready manifest conforming to `12_Prepared_Data_Contract/manifest.schema.json`, including `contract_version: northstar-prepared-data/v1`, `generated_at`, and one `datasets[]` entry per releasable dataset. Preserve the existing file-integrity manifest under a different name if needed.
2. **Observation record mismatch.** Generate import-ready `market-observations/v1` CSVs with all 19 required fields. Do not arbitrarily fabricate `boundary_version`, release timestamps, MOEs, or geography mappings. Use explicit documented nulls or source-defined fields where allowed by the contract. Preserve ACS 90% MOEs, survey vintages/sentinels, FHFA standard errors and base periods in typed observation metadata. Keep source-defined measurement units distinct.
3. **Missing-value semantics.** The prepared research CSVs correctly retain missing observations for coverage analysis; export a separate importable view **excluding null values** and set `expected_observations` to the nonmissing count. Preserve original CSVs and QA reports. Missing != 0.
4. **Geography approval is not resolved.** `customer_coverage=False` for important in-scope cities such as Salt Lake City, Lehi and Draper reflects municipal boundary overlap/seam review, not a determination that those cities are out of Northstar's scope. Do not blindly use these flags to hide these cities or assert their exclusion. Review the 13 cities and 52 ZIPs; distinguish municipal eligibility from individual address eligibility. The partial Utah County boundary is currently an approximate latitude cutoff, not a legal property boundary.

### P1 — Required for complete ownership/affordability scenarios

5. **Utah property-tax original and complete extract missing.** The 2025 505-page official tax-area PDF was not acquired as verifiable original bytes. Only four Morgan rows are transcribed and explicitly partial. No full five-county tax-area release is certified. Do not import those four records as a complete dataset.
6. **Property/address → tax-area crosswalk missing.** Even with tax-area rates, a street address cannot reliably be assigned a tax rate without a verified property/tax-area mapping. For now, require a user-provided property-tax estimate or clearly labeled estimate; do not claim exact tax.
7. **Rental coverage is sparse in some places.** ZORI city and ZIP histories can contain only 1–11 valid monthly values, despite the final month being present. Build per-feature eligibility rules (e.g. minimum 12 contiguous valid months for year-over-year growth, minimum 24/60 for longer windows; these are proposed engineering gates, not published Zillow standards). Current rent reference may still be useful but must be labeled by its scope/recency.
8. **ACS place-to-current-municipality review incomplete.** The five-year Census vintage and 90% margins of error are preserved, but all 68 selected place rows have customer-coverage flags set to false pending historical boundary review. A product geography crosswalk is required before using city-level ACS estimates as definitive local context.

### P2 — Operational hygiene and future product requirements

9. **Remove incomplete temporary files before final import/archive.** Four hidden `.zhvi_*.csv.*` files in `01_raw_data/` total about **156 MB uncompressed**. They are not the completed official source originals and should not be part of the customer import payload. Retain them only if a clear forensic reason exists; otherwise rebuild checksums and manifests after excluding them.
10. **Old handoff documents still describe 0 downloads and 43 tests.** They carry historical-warning labels, but could confuse agents. Make the root `README.md`, `05_documentation/FINAL_SOURCE_REPORT.md`, `03_quality_reports/run_status.json`, and new import manifest authoritative. Archive historical instructions separately.
11. **CPI October 2025 missing observation.** The gap is correctly recorded and must remain missing; future analysis should not silently forward-fill or treat it as zero.
12. **Data source releases are not time machines.** Current downloads can contain revised historical values; forecasts based on them are pseudo-real-time unless original publication vintages are available. Prevent future-leakage claims.
13. **Noncommercial does not remove usage/attribution rules.** Retain Zillow/FRED/FHFA/ACS/GIS attribution and review redistribution rights before publicly serving original data.

## Suggested dataset readiness by use

| Dataset | Local historical analytics | Safe auto-import *as shipped* | Personalized application use |
|---|---|---|---|
| Zillow ZHVI (metro, city, ZIP) | Ready | No — schema/manifest mapping | After geographic scope/fallback review |
| Zillow ZORI (metro, city, ZIP) | Ready with sparse-series caveats | No | Latest rents only where available; limited growth histories |
| FRED 30-year mortgage / CPI | Ready with noted CPI gap | No | National benchmarks, not personalized quotes |
| FHFA state/metro HPI | Ready for independent trend comparison | No | Index points, not property dollar values |
| ACS county/place | Ready with MOE and vintage caveats | No | County/municipal fallback only after geography review |
| Utah GIS geography | Candidate maps ready | No | Pending precise location eligibility and crosswalk review |
| Utah property tax | Incomplete | No | Exact property tax blocked; user-estimate fallback |

## Prioritized work for the two parallel projects

**Data preparation agent:**
1. Create an import-ready `northstar-prepared-data/v1` manifest and `market-observations/v1` views without overwriting the current research/data-quality files.
2. Include source_artifact hashes, prepared output hashes, per-dataset quality report hashes, preparation version, true observation counts, and supported geography mapping assets. Mark incomplete tax data `blocked` and not publishable.
3. Review the 13 municipalities marked for boundary review (especially SLC, Lehi, Draper) and the 52 crossing ZIPs; record provisional versus approved display flags separately from eligibility.
4. Add feature-level rental-history coverage flags and explicit geographic fallback guidance.
5. Obtain original tax PDF and tax-area crosswalk when possible; do not fabricate them.
6. Rebuild final ZIP after excluding stray partial downloads, then rerun unit tests, raw-vs-prepared reconciliation, hashes and schema validation.

**Backend / importer agent:**
1. Continue building the Django 13-entity schema, PostgreSQL constraints, and importer against the agreed contract **with synthetic fixtures**; do not wait for the tax dataset.
2. Refuse publication of the currently shipped manifest in its present format. Accept only the new verified contract manifest and hash-matched files.
3. Import complete validated datasets independently. Missing or blocked tax data should not block unrelated market data. Maintain active release pointers atomically and keep previous valid releases on failure.
4. Separate `research_only` metro views from user-facing local estimates. Do not treat unknown geographic eligibility as false or true by default.
5. Keep Docker startup independent of external downloads and missing prepared data; run idempotent prepared-sync only after migrations and keep previously published data intact on sync failure.

## What remains outside Phase 1–2

- Django and PostgreSQL implementation, actual importer, source publication API, React integration, financial calculations, and forecasting evaluation are not included in this ZIP.
- Full rent-versus-buy needs **user-provided** financial baseline, mortgage terms/down payment, insurance, HOA, repairs/maintenance, transaction costs and property tax or documented assumptions. Public market datasets alone cannot produce a personal recommendation.
- The pipeline is sufficient to begin researching appreciation and housing trends; it is not evidence of dependable future home-price prediction.

## Acceptance criteria before calling data handoff importer-ready

- [ ] Import-ready manifest passes the architecture's JSON Schema using its exact contract version.
- [ ] Every nonmissing observation export has the required 19-column schema and correct unique series-period identifiers.
- [ ] `expected_observations`, SHA-256s and QA artifacts match the *actual* exported bytes.
- [ ] Local market geographies are clearly separated into approved, needs-review, research-only, and national fallback.
- [ ] Important core cities are not silently excluded by GIS seam artifacts.
- [ ] Partial tax data is marked blocked and not automatically published.
- [ ] Every complete dataset imports twice without duplicate records; a failed newer release leaves old publications intact.
- [ ] Verified Docker startup does not depend on live publisher downloads.
