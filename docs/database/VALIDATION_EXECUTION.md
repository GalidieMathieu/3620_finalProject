# Actual validation execution ? November 15, 2026

## Resume under the 4 GB WSL cap

Using `docker compose -f compose.database-smoke.yaml -p northstar-smoke`:

| Executed check | Actual result |
| --- | --- |
| Empty RAM-backed DB migrations, repeat migrate | PASS; final graph 38 applied migrations, 17 new |
| `makemigrations --check --dry-run`, `check` | PASS; no drift or system-check errors |
| `test apps.market_data --noinput --verbosity 1` | PASS; 112 tests in 119.796 s, before width alignment |
| Foundation, table importer and PostgreSQL tests after 0012 | PASS; 26 tests in 37.871 s |
| `scripts/inspect_applied_schema.py` via Django shell | PASS; all active column types/nullability and physical constraints/indexes |
| Synthetic PostGIS transform/containment | PASS; EPSG:26912 result and expected containment |
| Offline audit/contract checks | PASS; 7 and 12 tests; Stage 1 no critical blockers |
| Host import preflight | FAIL capacity gate as expected: 30.57 GiB < 40 GiB; full import NOT RUN |

Samples during the main validation run showed a combined container maximum
of 625.3 MiB (database maximum 359.9 MiB; test worker maximum 266.4 MiB).
These are sampled observations, not continuous peaks or full-import forecasts.
The temporary DB used at most a 512 MiB tmpfs and was stopped after validation;
its container reports OOMKilled=false. The retained test volume was untouched.
Raw logs, schema inventory and samples are in
[runtime/low_memory_resume](runtime/low_memory_resume/summary.json).

Earlier execution history follows. Historical NOT RUN/failure entries are
superseded only where the resume results above provide fresh evidence.

| Executed command/check | Actual result and limit |
|---|---|
| `.venv/Scripts/python.exe -B scripts/test_audit_database_foundation.py` | PASS: 7 tests |
| `.venv/Scripts/python.exe -B scripts/test_table_file_contracts.py` | PASS: 10 current tests |
| `.venv/Scripts/python.exe -B scripts/audit_database_foundation.py --output docs/database/STAGE1_AUDIT.json` | PASS_WITH_NONBLOCKING_LIMITATIONS; no contract blockers |
| Initial `.venv/Scripts/python.exe -B scripts/inspect_database_models.py` before model changes | PASS: initial Django 5.2.19 check / 13 core models; current GeoDjango validation uses the container |
| `docker compose -f compose.database-test.yaml -p northstar-foundation-test build backend` | PASS: GeoDjango software libraries and locked dependencies installed; no datasets copied |
| Isolated `python manage.py migrate --noinput` through market_data 0008 | PASS: nine new migrations plus preserved historical/framework graph |
| Isolated `python manage.py test apps.market_data --noinput` | PASS: 103 tests, 124.975 s, before later additions |
| Isolated `python manage.py test apps.market_data.tests.test_foundation apps.market_data.tests.test_table_importer --noinput` | PASS: 19 tests, 13.991 s, covering subsequent bounds and COPY behavior |
| Focused four-test COPY rerun against the real NULL token | PASS: 4 tests, 7.787 s |
| Isolated `makemigrations --check --dry-run` and `check` before later additions | PASS: no changes; no system-check issues |
| `market_import_tables --report /evidence/interrupted_import.json --fail-after-table 6` | Expected controlled interruption: six table transactions / 5,668 rows committed, no finalization |
| `market_import_tables --report /evidence/import_retry.json` | Exact reuse of 5,668 rows confirmed; continued to 19 committed tables / 278,164 rows; spatial transaction later blocked by storage outage |
| Current optimized bulk-index test / latest SQL-default migrations | NOT COMPLETED / NOT RUN: Docker became unavailable |
| `docker compose --profile ops config --format json`, captured locally without printing credentials | PASS: shared backend image; migrate -> canonical-import -> API dependencies; configuration only |
| Python AST parsing and sealed manifest/catalog SHA checks | PASS after source edits |
| Full actual-data ORM/PostGIS integrity, release NOOP, restart and reconstruction | NOT RUN |
| Isolated stop / Docker progress recovery | FAILED: Docker HTTP 500; WSL process check unresponsive after C: reached zero free bytes |

Earlier failures were investigated: outdated tests now restore the full graph; the actual partial geometry index is repaired by a forward migration; the NULL token now matches the sealed manifest. Passing test runs above are real, but they do not certify the latest complete source graph or a finished import. The earlier full-file receipt is reused for unchanged canonical data; no acquisition or source re-preparation ran.
