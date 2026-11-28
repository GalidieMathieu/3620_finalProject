# Prepared-data importer — Phase B2

The importer consumes local, unpacked `northstar-prepared-data/v1` manifests and
the exact 19-column `market-observations/v1` CSV contract in `contracts/v1/`.
Provider formats, collectors and the offline export bridge remain independent
in `data_pipeline/`. Research manifests and CSVs are not importer inputs.

## Commands and startup

From the project root with the core stack running:

```bash
docker compose run --rm market-sync
docker compose exec -T api python manage.py market_status --all
```

The one-shot service mounts `market_import_drop/` at `/imports:ro` and retains
verified artifacts in the existing `market_artifacts` volume. To use another
local directory, set `MARKET_IMPORT_DROP_DIR`; never mount credentials as input.
The image contains approved contracts under `/opt/northstar/contracts/v1`, but
contains no datasets, pipeline, research documentation or `.env`.

Supported wrappers `scripts/start.ps1` and `scripts/start.sh` start core services,
wait for health and then run sync with `--publish --trigger startup`. Use
`-NoBuild` (PowerShell) or `--no-build` (Bash) after building images for offline
startup. Sync errors produce a warning and wrapper exit zero while core services
stay running. A core startup failure remains an error.

Plain `docker compose up --build -d` starts core services and migrations only.
It does **not** synchronize. Explicitly targeting `market-sync` activates the
optional service; it is otherwise excluded by the `ops` profile. Rebuild it after
backend changes: unlike the development API, its code is baked into the image.

Backend commands (the API container has no `/imports` mount by default):

```bash
python manage.py market_sync_prepared --root /imports --publish
python manage.py market_sync_prepared --root /imports --dataset fred_cpiaucsl
python manage.py market_status --all
python manage.py market_status --dataset fred_cpiaucsl
```

Without `--publish`, valid releases are retained as `STAGED`. A later `--publish`
activates the same candidate; repeating staging alone returns `NOOP`.
`market_import_prepared` is a synchronization alias.
Commands emit JSON summaries. Status includes scope, release count, active
observation count, last check/import and active validation summary.

| Outcome | Meaning | Exit |
| --- | --- | --- |
| `NO_INPUT` | Missing directory or root manifest; no catalog or audit writes | 0 |
| `NOOP` | Eligible snapshot already imported; no new observations/artifacts/events | 0 |
| `STAGED` | Validated snapshot retained without publication | 0 |
| `PUBLISHED` | At least one candidate activated | 0 |
| `REJECTED` | Invalid contract/content/scope/eligibility | 2 |
| `FAILED` | Unexpected storage/database/publication failure | 1 |

An explicitly blocked/pending entry reports per-dataset `REJECTED` with
`expected_block=true` and an informational audit issue; it does not make the
bundle command fail. Unexpected rejected/failed datasets set bundle exit 2/1
even if independent valid datasets publish. The approved schema is validated as
a whole first: malformed JSON, duplicate identities or schema-invalid entries
reject the envelope before any dataset is processed. There is no reliable dataset
identity to audit for an invalid envelope, so its diagnostic is emitted as JSON.

## Verification and storage

`prepared_import/manifest.py` validates the checked-in JSON Schema locally;
no remote schema or provider URL is fetched. `artifacts.py` bounds file sizes,
rejects traversal, absolute/noncanonical paths, symlinks/junctions and nonregular
files, and uses descriptor-relative `O_NOFOLLOW` reads on Linux. Only unpacked
CSV input is supported; archives are rejected rather than extracted. JSON rejects
duplicate keys and nonfinite constants. CSV headers/order, field/row limits,
types, finite decimals, dates, period bounds, units, metric/series definitions,
duplicate keys, row counts and quality reconciliation are independently checked.

Verified bytes are hashed while copied to a private content-addressed store,
atomically installed without replacing existing files, and parsed from that
snapshot. Existing retained bytes are checked before reuse. Rejected candidates
can leave unreferenced verified files; automatic artifact garbage collection is
not implemented. Immutable artifacts and ordered release associations preserve
manifest, prepared rows, QA, geography mapping and multiple source inputs. Missing
original source bytes require explicit checksummed external-retention provenance;
they do not become fictional local artifacts. Large QA documents stay in files.

Known environment credentials and private-key markers are rejected in artifact
content; URL user information/credential parameters and metadata credential keys
are rejected. Diagnostics use bounded codes/messages and never upstream exception
text or SQL parameters. Input directories are operator-controlled, read-only
handoffs, not arbitrary internet uploads. Update bundles atomically rather than
editing the active drop while synchronization is running.

Approved source/product definitions live in `policies.py`. The importer does not
infer a unit, scope, adjustment, housing segment, calendar period or source
geographic identity from a filename. Adding a new product or methodology requires
an explicitly reviewed policy. Source publication/retrieval times remain distinct;
unknown publisher dates stay null. No missing value is replaced with zero.

`0003_exact_observation_precision` fixes the verified B1/B1.5 integration mismatch:
51,590 prepared Zillow values need more than eight decimal places (maximum 13).
`NUMERIC(34,18)` retains those values exactly and preserves the previous 16-digit
integer range. Values needing more than 18 fractional digits or 16 integer digits
are rejected before staging, never rounded. Reverse migration refuses values that
would lose precision/range. Contract files and all 13 entity relationships remain
unchanged.

## Transactions, idempotency and recovery

Each dataset gets an independent durable `ImportRun`. A session advisory lock
serializes that dataset's validation/staging/publication across importer processes.
A short shared transaction lock serializes catalog registration. Observations are
bulk-inserted in batches of 1,000 in a transaction with protected artifacts and a
pending release. Database constraints, exact counts and existing catalog definitions
are checked before the release becomes immutable `validated`.

A separate publication transaction locks `MarketDataset`, changes the active
`DatasetPublication` pointer and appends `PublicationEvent` with the same timestamp.
The existing deferred PostgreSQL triggers verify that pair at commit. Readers
selecting the active release see one complete snapshot. Old releases remain intact.
Failed staging rolls back its rows; failed publication rolls back its pointer/event
and retains the validated candidate for retry. A failure audit survives either
rollback. Unrelated datasets continue. Storage snapshots may survive a DB rollback.

The fingerprint covers verified prepared/QA/geographic/input hashes, contract,
preparation version, scope, measurement product and provenance metadata plus the
explicit precision policy. Bundle generation time and transport paths are excluded.
Provenance/preparation changes can create a new release even with unchanged values.
Repeated accepted content adds only an audit/check timestamp. Re-delivering an
already published older snapshot reports `NOOP`; it never implicitly rolls back
the active dataset. A previously staged, never-published snapshot can be published.

New complete snapshots normally must retain every active `(series, date)` key.
Removed coverage rejects with `COVERAGE_REGRESSION`. A reviewed removal can use
`--allow-coverage-loss`; the release summary records the override and added/changed/
removed counts. This is not an automatic partial-snapshot merge. Failed candidates
never replace a valid active release. There is no automatic rollback command;
an explicit operator recovery can call the tested publication service with
`reason='rollback'`, after review, preserving history and its scope/coverage checks.

Local `northstar_local_v2`, research `northstar_research_metros_v1` and national
`national_benchmarks_v1` remain separate. Local city display approval is independent
of address verification; Salt Lake City, Lehi and Draper need not be discarded
because parcel boundaries require review. ZIP is not ZCTA; partial ZIP warnings and
unknown historical boundary vintages are retained. Logan remains research-only.
The incomplete tax release and unapproved FHFA state scope remain blocked.

## Troubleshooting and checks

For `HASH_MISMATCH`/`FILE_MISSING`, repair the external handoff rather than editing
database artifacts. For geography/measurement/count rejection, inspect the prepared
QA and mapping and correct them upstream. Rerun sync after correcting the handoff.
For `FAILED`, inspect the durable run/issue and container logs; its active publication
remains usable. A corrupt retained artifact is reported as `STORE_CORRUPT` and must
be recovered from verified bytes, not silently overwritten. Missing input is normal.

```bash
docker compose exec -T api python manage.py check
docker compose exec -T api python manage.py makemigrations --check --dry-run
docker compose run --rm migrate
docker compose exec -T api python manage.py test --noinput
docker compose run --rm --no-deps -v "$(pwd)/scripts:/verification:ro" market-sync python /verification/verify_market_import.py --root /imports
python scripts/verify_packaged_data.py
```

The read-only verification script checks referenced hashes, all active values,
periods, metadata, geography/series definitions, counts and retained artifact bytes.
Automated synthetic tests use only Django's isolated PostgreSQL test database.
Actual B2 commands, counts and limitations are recorded in
[`B2_VALIDATION.md`](../../../docs/implementation/B2_VALIDATION.md).
Market-data HTTP read APIs and consumer calculations are not part of B2.

For the verification mount in PowerShell, use the absolute path:

```powershell
$verificationMount = (Resolve-Path scripts).Path + ':/verification:ro'
docker compose run --rm --no-deps --volume $verificationMount market-sync python /verification/verify_market_import.py --root /imports
```
