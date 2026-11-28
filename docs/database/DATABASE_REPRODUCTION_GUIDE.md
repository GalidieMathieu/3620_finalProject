# Database reproduction and safe continuation

The latest schema is reconstructed and tested; full canonical-data reconstruction
is **not verified**. Do not acquire or re-prepare source data. Existing originals,
the sealed SQL-ready release and supplemental attestations are reused.

## Small schema/COPY checks without the large import

The following creates only a bounded RAM-backed database. It has no persistent
volume or host ports; stopping it discards **only this temporary synthetic state**.
Keep the retained integration database and normal application stopped while
running this alternative stack on the 4 GB WSL budget.

```powershell
docker compose -f compose.database-smoke.yaml -p northstar-smoke up -d --wait db
docker compose -f compose.database-smoke.yaml -p northstar-smoke run --rm backend python manage.py migrate --noinput
docker compose -f compose.database-smoke.yaml -p northstar-smoke run --rm backend python manage.py makemigrations --check --dry-run
docker compose -f compose.database-smoke.yaml -p northstar-smoke run --rm backend python manage.py check
docker compose -f compose.database-smoke.yaml -p northstar-smoke run --rm backend python manage.py test apps.market_data --noinput
docker compose -f compose.database-smoke.yaml -p northstar-smoke run --rm backend python manage.py shell -c "exec(open('/workspace/scripts/inspect_applied_schema.py').read())"
docker compose -f compose.database-smoke.yaml -p northstar-smoke stop db
```

These migrations/checks/tests were executed successfully during the resume;
see [migration validation](MIGRATION_VALIDATION.md) for chronology and counts.
No large canonical import is permitted in this 512 MiB temporary database.

## Full import ? blocked until capacity is available

Run the read-only host check before any import-bearing startup:

```powershell
python scripts/docker_resources.py --preflight --output .cache/docker-resource-audit/preflight.json
```

It currently rejects about 30.6 GiB free against a 40 GiB initial reserve.
Do not lower the threshold to repeat the disk-full incident. Container checks
also monitor workspace/Docker filesystem space with an 8 GiB runtime reserve,
but Linux virtual capacity does not measure Windows backing-drive availability.
Monitor host capacity continuously; WAL/index/staging growth can exceed estimates.
No cleanup or backing-drive relocation was authorized/executed in this resume.

After capacity is resolved, first inspect the retained isolated target's state.
It still has nine of the new migrations last confirmed applied and its large
spatial transaction is unconfirmed. It must not be reset or overwritten. Apply
remaining forward migrations only after confirming its identity/checkpoint.
The code ZIP and pre-import SQL checkpoint are pinned in
[RECOVERABLE_CHECKPOINT.json](RECOVERABLE_CHECKPOINT.json).

The isolated target commands for a later approved continuation are:

```powershell
docker compose -f compose.database-test.yaml -p northstar-foundation-test up -d --wait db
docker compose -f compose.database-test.yaml -p northstar-foundation-test run --rm backend python manage.py migrate --noinput
docker compose -f compose.database-test.yaml -p northstar-foundation-test run --rm backend python manage.py market_import_tables --report /evidence/import_retry.json
docker compose -f compose.database-test.yaml -p northstar-foundation-test run --rm backend python manage.py market_verify_tables --report /evidence/integrity.json
docker compose -f compose.database-test.yaml -p northstar-foundation-test run --rm backend python manage.py market_import_tables --report /evidence/repeat_import.json
docker compose -f compose.database-test.yaml -p northstar-foundation-test restart db
docker compose -f compose.database-test.yaml -p northstar-foundation-test run --rm backend python manage.py market_verify_tables --skip-full-geometry --report /evidence/after_restart.json
```

These full-data continuation commands have **not** passed. The isolated importer
checks its own initial filesystem capacity; run the host preflight while that
project is stopped first, then start only that project. Root preflight deliberately
rejects an already running isolated workload to prevent simultaneous stacks.

If reconstruction needs a new isolated target, obtain explicit authorization
before any database reset/deletion. Preserve this retained diagnostic volume;
never disable immutable guards to force a repair or silently merge export IDs
with arbitrary existing records. A fresh target requires its own capacity budget.

## Normal first application startup, after integration is verified

```powershell
./scripts/start.ps1
# Explicit rebuild when image dependencies or image-only source have changed:
./scripts/start.ps1 -Build
```

The graph is `db -> migrate -> canonical-import -> api -> frontend`.
Initial canonical population is automatic; later starts support verified NOOP.
Backend services share an image; no datasets are build inputs. Both wrappers
check host resources and allow 3600 seconds for startup. The first full startup
has not yet been executed and is not certified. Optional pgAdmin requires the
admin profile; avoid running the isolated project alongside the app.

## Reusable offline gate

```powershell
python -B scripts/test_audit_database_foundation.py
python -B scripts/test_table_file_contracts.py
python -B scripts/audit_database_foundation.py --output docs/database/STAGE1_AUDIT.json
```

Current pure checks pass (7 and 12 tests); Stage 1 passes with the documented
Mermaid rendering limitation. Do not regenerate existing supplemental manifests,
repeat source preparation, or rerun the full-file validator for unchanged facts.
