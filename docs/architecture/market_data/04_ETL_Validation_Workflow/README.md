# 04 — Prepared-data verification, import, revisions and publication

This replaces Django's former `download -> parse Zillow raw CSV` pipeline. Raw collection and source-specific preparation belong to the **external Python pipeline**. The importer below processes only validated **prepared** snapshots.

## Input bundle

The GPT-6/Work-produced archive is unpacked (by an operator or a future safe unpack command) into a trusted, read-only `./market_import_drop` directory and mounted as `/imports`. Its `manifest.json` must conform to section 12, and all referenced artifact paths must be relative and stay inside that root. ZIP files must be screened for zip-slip, symlinks, decompression bombs and untrusted file types before unpacking.

## Startup workflow

1. `docker compose up -d --build` starts `db`, one-shot `migrate`, `api`, and `frontend` in that order. Backend HTTP readiness does **not depend** on source availability.
2. The project's `start.sh` / `start.ps1` **always** executes `docker compose run --rm market-sync` after startup. That job scans every approved `datasets[]` entry in the manifest.
3. If no manifest exists: record/print `NO_INPUT`; app remains available. If manifest exists but malformed/untrusted: report failure; preserve existing published releases. For missing/rejected entries, report per-dataset errors.
4. For each declared complete validated dataset: independently verify exact bytes, parse/inspect normalized schema, validate geo/metric/dates, compare with published coverage, stage and activate only if eligible.
5. On second launch with identical input: report `NOOP`, keep release/observation counts unchanged. If files or transformation version changed: create a candidate, verify changes, publish or reject.

## Verification steps (defense in depth)

- Confirm `contract_version` supported and manifest schema unambiguous.
- Validate dataset codes against configured allowlist, scope ID, metric/segment/methodology/frequency/units and geographic identifiers. **Do not trust filename or display name alone.**
- Check every referenced file exists, resolves beneath `/imports`, is a regular non-symlink file, meets type/size limits, and matches SHA-256.
- Check dataset quality report is present, source-provenance references are traceable, and `quality_status = validated` is coherent with observed facts. Merely asserting a passing status is not sufficient.
- Read prepared CSV/Parquet strictly: no extra duplicate `(series_key,reference_date)`, no invalid Decimal values, no dates/frequency contradictions, no missing required fields, no unsupported/unknown geographies, no unapproved range.
- Apply **metric-specific** business rules: ZHVI >0; a mortgage rate of exactly 0 is not inherently an invalid number; FHFA/CPI index points are not USD; ACS multi-year periods are not converted to monthly samples.
- Recompute counts, minimum/maximum dates, unique geography/series counts and compare with manifest/quality report. Flag previous-published coverage loss as a release regression requiring review or explicit policy.
- Avoid classifying Logan's historical research inclusion as authority to serve Cache County as a local user geography.

## Stage and publish

1. Create `ImportRun` record, gather issues. Resolve/create expected DataSource, MarketDataset, Geography, MarketMetric and MarketSeries references using stable IDs.
2. Compute `release_fingerprint` from **canonical dataset descriptor + all input artifact hashes + prepared hash + preparation version + contract version + scope + declared source vintage**. The exact canonicalization format is documented and unit-tested. Identical payload -> same fingerprint; changed bytes OR version -> potentially new release.
3. Copy verified raw/prepared/report/manifest files to private content-addressed **persistent** storage, register `DataArtifact` and `ReleaseArtifact` links; no overwrite in place.
4. Stage candidate observations in a transaction. Candidate cannot become `validated` if stage was incomplete. Use bulk inserts in batches for efficiency; streaming prevents loading all sources unnecessarily into memory.
5. Calculate a revision diff against the active release: added/changed/removed values, series, geography and date coverage. Require validation/coverage policy before publication.
6. In a **separate publication transaction**, lock `MarketDataset` (handles first publish), recheck state, atomically update the active `DatasetPublication` pointer, append `PublicationEvent`, then commit.
7. Failed candidate is audited; prior published data remain readable. Any source snapshot that is only a partial incremental update must be **reconstructed as a complete dataset release** by the preparation pipeline before it can replace the active snapshot.

## Idempotency / failure matrix

| Condition | Expected result |
|---|---|
| No prepared ZIP/manifest yet | `NO_INPUT`, app still boots; market status `not_ready` if no active data |
| Identical input + version seen before | `NOOP`, no new observations, optionally new audit run |
| Input changed but values identical | New artifact/fingerprint may exist; no unnecessary publication event if semantics unchanged; document rule |
| New validated full release | Stage, compare, atomically publish per dataset |
| Invalid hash/manifest/units/geography | Reject that entry or whole manifest according to trust boundary, keep active release |
| Missing observation within existing scope | Reject or require explicit review based on source-specific policy; never silent zero-fill |
| No internet | No impact on startup import; it uses local files |
| Two `market-sync` runs concurrently | Dataset-specific lock/advisory lock and unique constraints prevent duplicated rows/pointers |
| Crash during staging/publish | DB transactions prevent partial active visibility; retry safe |
| One data source fails, another valid | Continue eligible independent datasets, report partial completion |
| Run with a new source version after restart | Reconcile, validate, publish changed snapshots only |

## Version and release contract

Each dataset gets its own release history. Bundle contains multiple datasets, which may be published at different times. If the simulator needs logically simultaneous inputs, it must explicitly choose a documented snapshot set; do not invent a single as-of date across unrelated publications. `source_published_at` is nullable when provider publication date is unverified. A current historical Zillow file can contain revised values for earlier years; never present them as if they were available to a forecaster at those earlier dates.

## Network refresh is not a startup task

Run the source collector/preparation pipeline separately (manually or scheduled outside HTTP handling). Verify any API keys using environment configuration; scraping only where allowed. Place the resulting fully prepared files in the import drop, then run `docker compose run --rm market-sync`. **No network download is necessary or allowed inside the prepared importer.**

## Operator commands

```bash
python manage.py market_status --all
python manage.py market_import_prepared --root /imports --dataset zillow_zhvi_metro_mid_tier_sa
python manage.py market_import_prepared --root /imports --dataset zillow_zhvi_metro_mid_tier_sa --publish
python manage.py market_sync_prepared --root /imports --publish
```

The import command returns a structured summary per dataset and nonzero exit for invalid/failed inputs. It can return `0` with explicit `NO_INPUT` and `NOOP` statuses under the documented startup policy; the UI and status endpoint must still report data readiness accurately. The project's start script prints a warning but does not destroy/rollback the app when import fails.
