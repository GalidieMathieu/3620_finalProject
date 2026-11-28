# Phase B1.5 - Executed offline export, 2026-11-10

Implemented and executed the existing pipeline's offline export extension.
The active v1 manifest is [`market_import_drop/manifest.json`](../../market_import_drop/manifest.json).
It selects release **`v1-a56128014a0f8cb65fe43d89`**, with 11 validated contract
candidates, two blocked datasets, and **56,969 exported numerical observations**.
No Django import, database publication or later-phase work was performed.

The final release contains 115 files (about 422.4 MB, including retained source
bytes). Its [SHA-256 inventory](../../market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/SHA256SUMS.json)
lists 114 files; the checksum index excludes itself by design. The root manifest
and convenience README select/describe this release. Intermediate exports created
while developing this task were removed after checking their paths; original
source/research directories were never deleted or overwritten.

## Reconciliation of actual local data

Every research row is either exported or represented in an exclusion report with
its original row number, date, classification, reason and complete source fields.
No missing value was changed to zero, and no original observation was removed.

| Research dataset | Research rows | Finite | Missing | Invalid | Exported | Excluded total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ACS counties | 30 | 30 | 0 | 0 | 24 | 6 |
| ACS places | 408 | 403 | 5 | 0 | 403 | 5 |
| FHFA metro | 824 | 728 | 96 | 0 | 728 | 96 |
| FHFA state | 206 | 206 | 0 | 0 | 0 | 206 |
| FRED CPIAUCSL | 957 | 956 | 1 | 0 | 956 | 1 |
| FRED MORTGAGE30US | 2,902 | 2,902 | 0 | 0 | 2,902 | 0 |
| ZHVI city | 19,581 | 18,895 | 686 | 0 | 18,895 | 686 |
| ZHVI metro | 1,284 | 1,219 | 65 | 0 | 1,219 | 65 |
| ZHVI ZIP | 28,248 | 25,304 | 2,944 | 0 | 25,304 | 2,944 |
| ZORI city | 6,345 | 2,498 | 3,847 | 0 | 2,498 | 3,847 |
| ZORI metro | 564 | 479 | 85 | 0 | 479 | 85 |
| ZORI ZIP | 10,152 | 3,561 | 6,591 | 0 | 3,561 | 6,591 |
| **Statistical total** | **71,501** | **57,181** | **14,320** | **0** | **56,969** | **14,532** |
| Morgan tax excerpt, separately | 4 | 4 final-adopted rates | 0 | 0 | 0 | 4 |

Exactly **212 finite statistical rows** are deliberately excluded: 206 Utah-wide
FHFA records have no compatible approved statewide scope; six ACS metrics describe
all Utah County rather than Northstar's northern corridor. The county derivative
is explicitly named `acs_2024_5year_four_full_counties` and is a complete snapshot
of those four configured counties. The original five-county research CSV is retained.
The four tax excerpt records are outside the historical 71,501 statistical-row total.

Machine-readable evidence is in
[`quality/reconciliation.json`](../../market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/quality/reconciliation.json),
the per-dataset quality files, and `quality/excluded/*.csv`. Tax evidence is in
[`quality/tax_area_2025.json`](../../market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/quality/tax_area_2025.json).

## Geography and measurement findings

- The reference artifact includes 69 approved municipality display candidates,
  101 approximate postal ZIP candidates and 232 source-defined geography identities.
  Fifty-two ZIPs retain boundary-review/context-label requirements. ZIPs remain
  distinct from Census ZCTAs, and Zillow RegionIDs are preserved as text.
- Salt Lake City, Lehi and Draper are explicitly display-eligible while their
  existing seam/boundary-review flags remain true. Source `customer_coverage=False`
  is retained as historical metadata; it is not reused as an address/display gate.
- Every derived address/parcel-eligibility flag is false/not assessed. A display
  allowlist or ZIP overlap never certifies an address. Logan remains research-only.
- UGRC reference hashes and actual source edit timestamps are recorded. Historical
  Zillow/FHFA polygon versions are explicitly `unknown_source_boundary_version`,
  not fabricated dates. This is an acknowledged unversioned source identity, not
  a certification of historical polygons matching current UGRC boundaries.
- Census place namespace, full GEOID, name and native `place` designation remain
  in metadata. The contract's `city` level is explicitly a subcounty hierarchy
  alias; it does not assert legal city status or identical municipal geometry.
- Source units and definitions are unchanged: ZHVI typical home value, ZORI observed
  monthly rent, percentage mortgage rates at original weekly dates, CPI index
  levels, and FHFA all-transactions NSA indexes. FHFA state and metro bases are
  separately identified as 1980Q1=100 and 1995Q1=100.
- ACS observations carry `multi_year`, period 2020-01-01 through 2024-12-31,
  2020–2024 vintage, original raw suppression codes and 90% MOEs. The unchanged
  2024-12-31 reference date is explicitly a vintage label, not a December-only
  measurement. Five suppressed/missing estimates are excluded; unavailable MOEs
  on otherwise valid estimates stay explicitly null with their original tokens.
- Source release/publication timestamps stay null where not verified. Actual
  retrieval timestamps are retained separately; HTTP Last-Modified is not treated
  as a proven publisher release date.

The geographic artifact is
[`metadata/geography.json`](../../market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/metadata/geography.json).
Mappings, provider metadata and retained-input inventories are adjacent files.

## Rental-history availability

Availability is evaluated using actual calendar months. A YoY flag requires the
latest source month and t−12; a complete one-year window requires all 13 monthly
observations. An internal gap can therefore allow an endpoint comparison while
preventing a complete-window claim. No numerical rent growth was computed.

| ZORI series | Series | Latest source month available | YoY pair | Complete 13-month window | Two-year pair | Five-year pair | Valid months per series |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| City | 45 | 45 | 34 | 31 | 34 | 16 | 1–141 |
| Metro | 4 | 4 | 4 | 4 | 4 | 3 | 56–141 |
| ZIP | 72 | 72 | 58 | 56 | 55 | 21 | 1–125 |
| **Total** | **121** | **121** | **96** | **91** | **93** | **40** | varies |

“Latest” means the latest month in these preserved source files, **2026-09**,
not the current calendar month or a new provider retrieval. Insufficiently supported
pairs/windows remain unavailable. First/last valid dates, explicit/absent missing
months and longer complete-window flags are in
[`quality/rental_availability.json`](../../market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/quality/rental_availability.json).

## Actual validation and test results

| Status | Command / check | Actual result |
| --- | --- | --- |
| PASS | `.venv/Scripts/python.exe data_pipeline/export_prepared.py --root . --output market_import_drop` | Executed full conversion and bundle validation; current release generated with the counts above. |
| PASS | Same command again | Returned `REUSED`; manifest SHA-256 unchanged; no new output version or preparation rerun. |
| PASS | Approved manifest JSON Schema | Draft 2020-12 validation with format checking passed; no contract fields added or schema files modified. `status` and complete/partial flags carry publishability; extra flags live in QA/metadata. |
| PASS | 19-column observation contract | All 11 exported CSVs have exactly the approved columns in order; all 56,969 values are finite/nonmissing, and duplicate series/date identities are rejected. |
| PASS | Independent source-row reconciliation | Every output value is Decimal-equal to its original research value; dates, native source IDs/names, units, segments and adjustments match. Exported and excluded row sets account for all 71,501 statistical rows exactly. |
| PASS | Source provenance, artifact integrity and retained inputs | Every manifest-referenced hash and all 114 inventory hashes match actual bytes. Retained input files match original snapshot hashes. No path traversal/symlink or credential-bearing input is accepted. |
| PASS | Geographic flags and scope tests | City display flags are independent of address flags; boundary warnings retained; 52 partial ZIP candidates stay flagged; Logan research-only; whole Utah County not relabeled as the corridor. |
| PASS | Rental availability verification | Every actual series report checked against its original research month set and 12/24/60-month pairs and consecutive windows. Tests cover 12 versus 13 months, gaps, missing latest data and longer histories. |
| PASS | Tax and unsupported-scope blocking | Tax manifest entry is blocked/partial with 0 observations and no prepared file. FHFA state is blocked with no v1 observations; originals retained. |
| PASS | Independent raw-to-research audit | Existing audit executed via `--root` and new `--report-dir` inside the new release. All selected numerical cells/ACS MOEs, source hashes, API bodies/paging and geographic review checks passed with the existing documented limitations. Historical reports were not overwritten. |
| PASS | `python scripts/verify_packaged_data.py` before/after | All 107 original immutable research/provenance files match; 4 incomplete hidden fragments remain excluded; 0 failures. |
| PASS | Explicit fragment filename check | None of the four names in `original_file_path_mapping.json` were reintroduced into the output. |
| PASS | Credential scan | All retained/derived release files, manifest and checksum inventory scanned; local secret values and suspicious API/password assignments rejected; no real credentials found. `.env` is never copied. |
| PASS | Windows `python -m pytest -q -p no:cacheprovider` from `data_pipeline/` | **81 passed in 4.22s**: original 46 plus 35 new export test cases. Python 3.14.7. |
| PASS | Same tests on Linux/Python 3.12 | **81 passed in 2.28s**, using read-only source/data/contracts mounts. |
| PASS | `python -m black --check --workers 1 data_pipeline`, `python -m tabnanny data_pipeline`, compile checks | All 30 Python files formatted; no syntax/indentation errors. JSON Schema package tested: 4.26.0; Black: 26.10.1. |
| NOT RUN | Django database importing, release publication, import idempotency, REST APIs, calculations, forecasting, React/startup changes | Outside B1.5; no such implementation or execution attempted. File-contract conformance is not an end-to-end import test. |
| NOT RUN | New provider retrieval or normalization | Intentionally excluded. Only a JSON Schema dependency/test packages were installed; no source datasets downloaded. |

Independent audit evidence is retained under
`quality/independent_raw_audit/` in the active release. Its status is
`PASSED_WITH_DOCUMENTED_LIMITATIONS`, preserving the existing seam/coverage and
missing-tax limitations rather than implying parcel-level certification.

## Precision and B2 readiness

**51,590 exported Zillow values require an explicit precision decision before
storage in B1's `NUMERIC(24,8)`.** The v1 CSV contract permits their exact decimal
strings, which are preserved without float conversion or rounding. Each affected
record is flagged and retains its original research lexeme in metadata.

This task does not silently quantize those values or change the database schema.
B2 must choose/disclose its storage policy while retaining exact original values;
simply passing these strings to Django `full_clean()` would reject excess decimal
places. No claim of end-to-end database compatibility or publication is made.

The files, counts, schema, checksums and provenance are ready for B2 importer
implementation with that explicit precision handoff. Historical source polygon
vintages remain unknown and must be handled as unversioned source identities,
not used as exact address geometry. FHFA statewide publication requires a separately
approved scope decision. The incomplete tax source and missing parcel crosswalk
remain blocked. No contracts or B1 models/migrations were changed to hide these limits.

## Files created/modified

Created source/test files:

- `data_pipeline/export_prepared.py`
- `data_pipeline/northstar_data/export_bridge/__init__.py`
- `data_pipeline/northstar_data/export_bridge/__main__.py`
- `data_pipeline/northstar_data/export_bridge/common.py`
- `data_pipeline/northstar_data/export_bridge/mappings.py`
- `data_pipeline/northstar_data/export_bridge/geography.py`
- `data_pipeline/northstar_data/export_bridge/availability.py`
- `data_pipeline/northstar_data/export_bridge/build.py`
- `data_pipeline/northstar_data/export_bridge/validation.py`
- `data_pipeline/tests/test_export_bridge.py`
- `docs/implementation/B1_5_VALIDATION.md` (this report)

Modified:

- `data_pipeline/audit_live_data.py`: made the existing audit callable and added
  separate report output while preserving legacy defaults; no source normalization.
- `data_pipeline/requirements.txt`: JSON Schema validator dependency only.
- `data_pipeline/README.md`, root `README.md`: export commands, current outputs/limits.
- `AGENTS.md`: current authorized B1.5 boundary; other repository rules retained.

Generated private, gitignored output:

- `market_import_drop/manifest.json`, `market_import_drop/README.md`.
- `market_import_drop/releases/v1-a56128014a0f8cb65fe43d89/`: 11 observation CSVs,
  dataset QA/exclusion reports, metadata/source/geography/mapping files, rental and
  reconciliation reports, fresh independent audit evidence, README, checksum index,
  and retained raw/research/dictionary/QA/contract inputs. The linked SHA-256 index
  gives the full per-file inventory.

No original data/report/provenance files, contracts, Django models/migrations,
frontend, Docker setup or directory organization were changed. Provider data and
new exports remain excluded from Git and Docker images. **Stopped after B1.5.**
