# Working with an 8 GB host

Use the approved 4 GB WSL RAM ceiling, two CPUs and 1 GB swap. Run one Northstar
database at a time. Keep pgAdmin closed unless needed; it now requires the
`admin` profile. Avoid running pandas/GIS preparation, image builds and imports
at the same time. No always-running monitor was added.

The current database work is still interrupted. The existing test database is
stopped, the main app is not running, and C: has less than the 40 GiB initial
import reserve. Do not start a full import, reset its database or bypass the
reserve to finish the previous task. More verified disk headroom is required;
the complete database size and peak resource use are not certified yet.

Optional snapshots from the repository root, using an installed Python 3:

```powershell
python scripts/docker_resources.py
python scripts/docker_resources.py --inventory --output .cache/docker-resource-audit/snapshot.json
python scripts/docker_resources.py --preflight --output .cache/docker-resource-audit/preflight.json
```

Snapshots show Windows free RAM, host free disk, container memory, mounts,
limits, OOM flags, restarts and, when the main DB is running, PostgreSQL settings,
database/WAL sizes and volume free space. Commands time out after 25 seconds
each; inventory can take longer in aggregate. No container environment or
application log contents are collected. A service-unavailable result is explicit.
On Linux/macOS, Windows memory reporting is omitted.

When storage and import execution are approved again:

```powershell
# Reuse existing images. Missing images can be built by Compose.
./scripts/start.ps1
# Request rebuild explicitly after dependencies or image-only code change:
./scripts/start.ps1 -Build
# Refuse builds/pulls if working offline with prepared images:
./scripts/start.ps1 -NoBuild
```

Bash equivalents are `bash scripts/start.sh`, `--build` and `--no-build`.
Python defaults to `python`; Bash can set `NORTHSTAR_PYTHON=python3`.
Preflight runs before startup and rejects insufficient host space or a running
`northstar-foundation-test` stack. It does not start or stop anything itself.
Initial canonical import remains wired after migrations on the first ordinary
Compose startup; there is no manual seed step. API/frontend wait for its success.
That graph is configuration-validated, not end-to-end certified.

Plain `docker compose up` bypasses the Windows wrapper preflight. Its container
checks alone cannot reliably measure Windows free disk. Use the wrapper for
an import-bearing startup. Startup currently fails closed on insufficient
capacity rather than filling the drive. The conservative 40 GiB initial check
also applies to wrapper invocations that might ultimately be import no-ops.

After the app has been fully imported and verified, ordinary monitoring is:

```powershell
docker stats --no-stream
docker compose ps -a
docker compose logs --tail 40 canonical-import
# Optional admin UI; stop it after use:
docker compose --profile admin up -d pgadmin
docker compose stop pgadmin
# Stop core services while preserving containers and volumes:
docker compose stop
```

Logs report retained-artifact progress, table commits and bulk insert progress.
Watch Windows Task Manager alongside host disk snapshots during an import.
Stop the specific importer if host space approaches the 8 GiB runtime reserve
or Windows becomes unresponsive; an in-flight table rolls back, while earlier
tables remain committed. Rollback/recovery itself may need time and disk space.
Never start another import while one is active. OOMKilled=true or growing swap
means the workload needs investigation, not a restart loop or higher limit.

Do not run simultaneous full-stack rebuilds, full dataset validation or stress
tests merely to measure performance. Next database validation, when authorized,
should use small existing synthetic COPY fixtures first, then query the retained
real data without rewriting it. The 6.67-million-row import is not a benchmark.

See [the audit](DOCKER_RESOURCE_AUDIT.md) for actual PASS/FAIL/NOT RUN results
and [the storage inventory](DOCKER_STORAGE_INVENTORY.md) before considering
cleanup. No prune/reset/compaction commands are part of this workflow.
