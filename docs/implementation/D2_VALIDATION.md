# Phase D2 — file-based integration and preparation evidence

D2 is complete at the file-workflow boundary. The next task is independent data-readiness audit. No new market-data release, database model, migration, PostgreSQL import, application API, React interface or simulation feature was implemented or published.

## Executed result

Verified the complete D1 manifest/checksum seal (1,315 indexed artifacts plus the sealed manifest), reconciled D1 source/quality statuses and checked existing original sources. Promoted 38 verified logical source units: 26 Basic/LIR county products, address points, three tax sources, three Redfin products, FMR, income limits, two directional ZIP crosswalks and insurance comparisons. Incomplete/blocked SAFMR raw inputs, failed downloads and defective curve derivatives were excluded. Sources originally supplied in the Basic ZIP were verified and promoted without redownloading.

Raw snapshot: `data/raw/acquired/d1-4a1df79c1101e81fe2e0d897`. Its provenance descriptor retains original paths, hashes, receipts, retrieval dates and source versions, with unknown original dates left null. Original native curves and separate publisher-linearized responses are distinct. Supplementary sealed official methodology/access documents are archived under `data/reports/acquired/verification/source_documentation/`, with their own checksum manifest; they are supporting evidence, not additional validated observations.

Completed workflow: `d2-888ff3309e4b82fdf6d92e7e`. Current manifest: `data/reports/acquired/manifest.json`. Version-specific manifest: `data/reports/acquired/d2-888ff3309e4b82fdf6d92e7e/manifest.json`. Prepared outputs: `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/`. The manifest indexes actual bytes, source descriptors, contracts, preparation code, reference hashes and dependency versions. It was selected only after file validation passed. No file was copied into `market_import_drop/` or any Docker image.

## Numerical exports

143,983 observations across eight source-specific research exports, each with exactly the approved 19 ordered columns, finite Decimal text, source units and native frequency/period semantics. No missing value becomes zero. Duplicate series/date checks, metric missingness, source exclusions and per-series temporal coverage are recorded.

| Dataset | Full research observations | Approved-scope candidate observations |
|---|---:|---:|
| redfin_county_monthly | 60,070 | 18,509 |
| redfin_metro_monthly | 23,106 | 23,106 |
| redfin_price_drops_county_monthly | 9,988 | 3,083 |
| hud_fmr_fy2027 | 65 | 20 |
| hud_income_limits_fy2026 | 325 | 100 |
| utah_tax_area_rates_2025 | 5,178 | 2,484 |
| utah_tax_components_2025 | 45,023 | 25,961 |
| insurance_hypothetical_2025 | 228 | 0 |

The candidate manifest at `data/prepared/acquired/d2-888ff3309e4b82fdf6d92e7e/numerical/candidate_manifest.json` validates against the **unchanged** `northstar-prepared-data/v1` schema. All seven entries remain **pending**, because independent audit and future backend metric/geography policies are not authorized here. Its paths resolve against this repository root. Quality reports explicitly distinguish full-research counts from candidate-subset counts; they do not assert backend import readiness.

The approved manifest enum has no extended-county research scope. Those observations remain in the full 19-column research files, not disguised as local coverage. Candidate local exports include four complete primary counties, excluding whole Utah County and extended research counties. Metro exports use the existing labelled research-metro scope, including Logan. The geographic reference file preserves the approved display allowlist; new native Redfin/HUD/tax IDs, county-FIPS relationships and boundary uncertainty are explicit in observation metadata and require future importer-policy review.

Redfin level percentages retain source percent units, e.g. 98.51 means 98.51%, not 0.9851. Source seasonal rows remain distinct; NSA-labelled columns stay NSA even in adjusted source rows. MOM/YOY/WOW derived columns remain in originals. Ninety-four county metric cells and 1,582 price-reduction cells are missing. Thirty-four negative adjusted metro level values remain in raw/quarantine and are excluded from scalar observations. D2 reports both original missingness and internal observed-span gaps.

HUD FMR is bedroom-specific gross policy rent, distinct from ZORI asking rents, observed leases and quotes. FY2027 periods are fiscal-year labels, not future market forecasts. HUD income thresholds and area median family income are not observed ACS household incomes; their reference date is a program-year label and unknown effective bounds remain empty. Insurance retains 228 offered values and 92 unoffered/missing cells from the complete 320-cell source, with insurer/scenario/deductible/coverage context. It is not an area average or personalized quote.

The complete official 2025 tax PDF was re-extracted and independently reconciled: 505 pages, 1,726 area totals, 15,104 components, separate certified/proposed/adopted columns, exact component sums and all blank cells preserved. Original nomenclature has 124 pages and 1,704 rows; duplicate/native namespaces remain intact. County ordinal, FIPS, alphanumeric area ID, extension and tax year are distinct. Three standalone entity references without rate cells remain in original/D1 page evidence, not invented tax observations.

## Spatial exports and relationships

32 separate GeoPackages contain 3,519,167 source features. Basic and LIR overlap; combined counts are not unique properties. Original fields/IDs/CRS and geometry are retained, with additional `ns_` identity, vintage, coverage and quality fields. No original geometry is repaired. Snapshot IDs do not imply stable property identity across publisher releases. Contract: `contracts/spatial/v1/README.md`, machine descriptor schema and relation definitions beside it.

| Prepared source | Features | Null geometry | Invalid geometry retained |
|---|---:|---:|---:|
| parcels_basic_box_elder | 53,461 | 0 | 0 |
| parcels_basic_cache | 60,493 | 0 | 0 |
| parcels_basic_davis | 128,541 | 0 | 0 |
| parcels_basic_juab | 16,208 | 0 | 0 |
| parcels_basic_millard | 17,670 | 0 | 0 |
| parcels_basic_morgan | 8,627 | 0 | 0 |
| parcels_basic_rich | 11,809 | 0 | 0 |
| parcels_basic_salt_lake | 398,629 | 0 | 0 |
| parcels_basic_sanpete | 12,064 | 0 | 0 |
| parcels_basic_summit | 43,908 | 0 | 0 |
| parcels_basic_utah | 285,970 | 0 | 87 |
| parcels_basic_wasatch | 32,248 | 0 | 0 |
| parcels_basic_weber | 115,622 | 0 | 0 |
| parcels_lir_box_elder | 46,730 | 0 | 0 |
| parcels_lir_cache | 76,763 | 0 | 0 |
| parcels_lir_davis | 152,563 | 0 | 0 |
| parcels_lir_juab | 15,259 | 0 | 0 |
| parcels_lir_millard | 27,255 | 0 | 0 |
| parcels_lir_morgan | 14,072 | 0 | 0 |
| parcels_lir_rich | 18,027 | 0 | 0 |
| parcels_lir_salt_lake | 399,432 | 0 | 0 |
| parcels_lir_sanpete | 12,976 | 0 | 0 |
| parcels_lir_summit | 37,294 | 0 | 0 |
| parcels_lir_utah | 289,858 | 0 | 0 |
| parcels_lir_wasatch | 31,843 | 0 | 0 |
| parcels_lir_weber | 153,163 | 0 | 0 |
| address_49057 | 118,445 | 0 | 0 |
| address_49011 | 142,416 | 0 | 0 |
| address_49035 | 541,141 | 0 | 0 |
| address_49029 | 5,481 | 0 | 0 |
| address_49049 | 249,494 | 0 | 0 |
| utah_tax_areas_2025 | 1,705 | 0 | 50 |

Utah Basic and Juab LIR prepared geometry uses the separately verified publisher-linearized representation because GDAL cannot faithfully read native true curves. The native curve source remains original. Shapefile native OBJECTID is retained; storage FID is not substituted where a source ID exists. Publisher GeoPackage timestamp formatting can produce GDAL warnings while successfully parsing; original encodings remain in immutable raw sources and prepared date values retain their meaning.

The address/parcel relation contains 1,056,977 rows and recomputes the same classification totals as D1:

| Classification | Address records |
|---|---:|
| AMBIGUOUS_MATCH | 85,146 |
| CONFLICTING_INFORMATION | 44,797 |
| UNIQUE_SPATIAL_CANDIDATE | 53 |
| UNMATCHED | 1,260 |
| VERIFIED_IDENTIFIER_MATCH | 925,721 |

It preserves all spatial candidate record IDs and literal source parcel identifiers. These matches do not certify ownership, mailing address, residency, primary residence or tax eligibility. All prepared property-eligibility flags remain false.

Tax candidates retain exact, extension, normalized-review and unmatched classes, represented feature counts, source ASOF, tax year and explicit unverified assessment year. No candidate becomes a certified property-tax join. Statewide tax geometry retains all 1,705 features and its zero Rate placeholders; those zeros are never adopted rates. HUD crosswalks retain all 359 pairs in each direction, 2026 Q2, original Decimal ratios, county and postal-ZIP namespaces, direction-dependent denominators and genuine residential zeros. Postal ZIP is not ZCTA.

Customer reference remains Weber/Davis/Salt Lake/Morgan plus the approved northern Utah municipal corridor through Provo. Lehi, American Fork, Pleasant Grove, Lindon, Orem and Provo remain included in the versioned official-boundary reference. Whole Utah County beyond it and Cache/Rich/Summit/Juab/Millard/Sanpete/Box Elder/Wasatch remain research. Statewide/national source originals do not expand customer coverage.

## Sources unsuitable for publication

Every new D2 artifact awaits independent audit; none grants publication approval. Detailed dispositions: `data/reports/acquired/d2-888ff3309e4b82fdf6d92e7e/dataset_disposition.json`, source-specific quality files and quarantine files.

- FY2027 SAFMR: blocked HTTP 202/empty workbook transport, not promoted.
- FY2026 SAFMR fallback: 368 acquired features but all ZCTA_ID relationship keys missing; incomplete and not promoted.
- Property-specific taxes: assessment-year alignment, taxable values/exemptions and reviewed parcel/tax geography remain unresolved. LIR CURRENT_ASOF is not a verified assessment year; source vintages can be stale, including Box Elder 2020. Davis/Box Elder tax-district attributes and other county fields have significant source missingness.
- Uncertain address matches, source-boundary seams, duplicate business identifiers, invalid geometry and publisher-linearized financial geometry use need review.
- Negative adjusted Redfin values are quarantined; missing cells remain absent observations. Other national regions and unacquired city/ZIP aggregates are not labelled validated local products.
- Insurance examples cannot replace personal quotes. HOA, utilities/usage, maintenance, closing costs and mortgage fees require disclosures, quotes or editable assumptions.
- Existing partial Morgan excerpt and existing FHFA-state importer/scope block remain unchanged. Neither is silently converted into a publishable dataset.

Initial incomplete build directories without completed manifests remain unselected diagnostic evidence: d2-d7717bad6d5c0479a4987b19. The early reverse-crosswalk key error was corrected and covered by a passing regression test. Only the completed workflow pointer identifies an auditable release.

## Actual checks

| Check | Result | Evidence |
|---|---|---|
| compile_check | PASS | data/reports/acquired/verification/compile_check.txt |
| credential_scan | PASS | See verification/tests.json |
| database_imports_migrations_publication | NOT RUN | Prohibited in Phase D2; only the separate preservation script executes read-only table fingerprints. |
| dependency_check | PASS | data/reports/acquired/verification/dependency_check.txt |
| format_check | PASS | data/reports/acquired/verification/format_check.txt |
| packaged_originals | PASS | data/reports/acquired/verification/packaged_originals.txt |
| pipeline_tests | PASS | data/reports/acquired/verification/pipeline_tests.txt |
| Complete file workflow validation | PASS | verification/workflow_validation.json |
| Unchanged source/code rerun | NOOP | verification/rerun.json |
| Numerical reproduction across two builds | PASS: all eight CSVs byte-identical | verification/numerical_reproducibility.json |
| Protected existing files | PASS: 385 unchanged | verification/preservation.json |
| All 13 Market-data table contents | PASS | Read-only repeatable-read count/content fingerprints |
| Original supplied parcel ZIP | PASS | SHA-256 comparison |

The executed pipeline suite contains 104 tests: existing 81 plus 23 new D2 tests. Error fixtures cover seal/hash changes, selective promotion, exact decimals/zero/missingness, duplicate identities, geographic exclusions, native percent/adjustment semantics, crosswalk direction/ratios, uncertain matches and source geometry preservation/loss. Full Django/database tests, migrations, PostgreSQL imports, publication, frontend builds and the independent data-readiness audit were NOT RUN for D2. No Django or React implementation changed. The original packaged-data checker still verifies 107 unchanged files and reports four known incomplete legacy fragments separately.

## Reproduction and next handoff

Use Python 3.14 and `data_pipeline/requirements-spatial.lock` in the separate pipeline environment. From the existing root:

```powershell
data_pipeline/.venv/Scripts/python.exe data_pipeline/prepare_acquired.py --root .
data_pipeline/.venv/Scripts/python.exe data_pipeline/prepare_acquired.py --root . --source-snapshot data/raw/acquired/d1-4a1df79c1101e81fe2e0d897
data_pipeline/.venv/Scripts/python.exe data_pipeline/prepare_acquired.py --root . --validate-only
python scripts/run_d2_checks.py
python scripts/verify_d2.py
```

The first form verifies D1 and reuses identical promoted bytes; the second uses permanent inputs without staging. The validated rerun returned NOOP and left prepared files unchanged. Numerical generation is deterministic for fixed input/code. Completed spatial containers are reused with exact hashes; a clean rebuild can have different container creation metadata, and no bit-for-bit clean-rebuild claim is made for GeoPackage metadata. Source values, geometry, IDs, schema and confidence rules remain reproducible. Existing reference files and the approved allowlist are explicit hashed inputs, not hidden database dependencies.

Inspect the current workflow manifest, all source-specific quality reports, native source originals/receipts, spatial contracts, uncertain relationships, exclusions and these actual tests during the next independent audit. Do not import, enable spatial database features or publish until separately authorized. D2 stops here.
