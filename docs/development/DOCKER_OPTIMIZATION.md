# Applied Docker optimizations

The owner approved global WSL2 values on November 15, 2026:

```ini
[wsl2]
memory=4GB
processors=2
swap=1GB
```

These settings were created in `%UserProfile%\.wslconfig` only after confirming
there was no existing configuration. They affect all WSL2 distributions, and
swap may consume up to another 1 GB of disk; 4 GB is the RAM ceiling, not a total
RAM-plus-swap ceiling. Docker's Windows processes also consume host memory
outside the Linux VM. No global WSL shutdown or Desktop preference edit was
performed. Docker was stopped, then launched with permission. The example at
`docker/wslconfig.low-memory.example` is a proposal template for other machines.
Microsoft documents global scope and application timing in its
[WSL configuration reference](https://learn.microsoft.com/en-us/windows/wsl/wsl-config).

Main and isolated Compose now declare the following limits. Before this change
none of these services had explicit memory/CPU limits. Limits are ceilings,
not preallocated reservations. Existing stopped containers retain their old
configuration until deliberately updated/recreated; no existing container was
recreated in this audit.

| Service | RAM | RAM + swap | CPUs | Lifecycle |
| --- | --- | --- | --- | --- |
| db | 2048 MiB | 2304 MiB | 1.5 | Core |
| migrate | 384 MiB | 512 MiB | 1 | One-shot before importer |
| canonical-import | 512 MiB | 640 MiB | 1 | One-shot before API/frontend |
| api | 384 MiB | 512 MiB | 1 | Core |
| frontend | 384 MiB | 512 MiB | 1 | Core |
| pgadmin | 256 MiB | 384 MiB | 0.5 | Optional `admin` profile |
| market-sync | 512 MiB | 640 MiB | 1 | Optional `ops` job |
| isolated backend | 512 MiB | 640 MiB | 1 | Optional `tools` job |

Normal DB/API/frontend ceilings sum to 2816 MiB (2.75 GiB); initial DB/importer
ceilings sum to 2560 MiB. Running every optional main service simultaneously
would total 4480 MiB and leave insufficient VM overhead. Do not do that, or
run the isolated database alongside the application. CPU limits share the
global two CPUs and do not reserve dedicated cores.

All services have `restart: "no"`, preventing repeated OOM restarts. Existing
healthchecks/dependency conditions remain. Logs rotate at 10 MB x 3 per
container. Explicit `mem_limit`, `memswap_limit`, `cpus`, logging and profiles
are supported by the installed Compose; see the
[Compose service reference](https://docs.docker.com/reference/compose-file/services/).

PostgreSQL command-line settings, applied on the next deliberately created
service container, preserve the data volume and connection variables:

| Setting | Value | Reason |
| --- | --- | --- |
| shared_buffers | 256 MB | Bounded shared cache within 2048 MiB DB limit |
| work_mem | 4 MB | Conservative per sort/hash operation |
| hash_mem_multiplier | 1 | Prevent doubling each hash allowance |
| maintenance_work_mem | 128 MB | Bounded index/vacuum allowance |
| autovacuum_work_mem | 64 MB | Bound each autovacuum worker |
| max_connections | 20 | Bound backend concurrency in local development |
| max_parallel_workers_per_gather | 0 | Avoid parallel query multiplication |
| max_parallel_maintenance_workers | 0 | Avoid parallel index workers |
| temp_file_limit | 2 GB | Per-process query spill ceiling, not a volume quota |
| max_wal_size | 1 GB | Checkpoint target; **not a hard WAL disk limit** |

work_mem can be used several times per query and across connections. These
settings do not mathematically guarantee all workloads fit memory. Explicit
temporary staging tables are **not covered** by temp_file_limit. Durability,
WAL, fsync, unique/FK/check constraints and lifecycle guards stay enabled. See
[PostgreSQL 16 resource settings](https://www.postgresql.org/docs/16/runtime-config-resource.html).

Importer changes preserve canonical values and per-table atomicity:

- gzip/COPY streams raw CSV records in statements capped at 5000 rows or 8 MiB
  plus one complete record. Quoted newlines, escaped quotes and NULL tokens remain
  byte-identical. A whole table stays in one transaction; no multi-million-row
  Python list is allocated.
- Configurable `NORTHSTAR_IMPORT_BATCH_ROWS=5000`, restricted to 1–20000.
- `NORTHSTAR_IMPORT_WORK_MEM_MB=8`, restricted to 1–16; previously the large-table
  path forced 64 MB. No parallel query workers for ingestion.
- SQL staging lives on PostgreSQL storage; Python buffers are bounded, while
  database temp files, indexes and WAL still require significant disk space.
- Existing fast-path secondary-index rebuilds remain inside the same table
  transaction. Unique/PK/FK/check/lifecycle constraints stay active. Rollback
  restores both data and indexes if copying, checks, index rebuilds or disk
  checks fail. The optimized database path still needs integration validation.
- Existing advisory lock serializes canonical imports within one database.
  It cannot prevent separate databases from competing for host resources.
- Initial workspace and configured Docker artifact filesystem checks require
  40 GiB free. Runtime checks require 8 GiB before tables/batches/index builds
  and after each 64 MiB COPY input. These are reserves, not capacity predictions,
  and cannot stop an individual SQL statement mid-flight.
- Host wrapper preflight independently checks C: before services start. Linux
  may report huge virtual free capacity while the Windows backing disk fills.
  Continue monitoring Windows free space during any approved future import.

No new data artifact, financial/geographic value, manifest or migration was
generated by these resource changes. Retried tables still require exact value
reconciliation; earlier completed table transactions remain resumable.

All data is now excluded from `.dockerignore` build inputs and remains available
through read-only runtime mounts. This reduces future build context transfer;
it does not reclaim old cache automatically. Backend services share one image.
Startup wrappers now reuse images by default and rebuild only missing images;
request `-Build` / `--build` after image-only source/dependency changes. `-NoBuild`
/ `--no-build` still forbids building/pulling.

Rollback is file-scoped: restore prior Compose resource/command/logging settings,
remove the new wrapper preflight and restore prior importer limits if needed.
No volume rollback is necessary. To undo global settings, preserve a copy of
the newly created `.wslconfig`, then remove only its three approved keys; any
later unrelated settings must remain. A WSL restart requires separate approval
if distributions are running. Do not reset Docker or remove database volumes.

## Owner-authorized RAM adjustment during the real import

The retained PostgreSQL container was increased from 1536 to 2048 MiB RAM
(2304 MiB RAM+swap) after the owner explicitly approved increasing that limit.
The global WSL ceiling remains 4 GB. This limit controls memory, **not database
storage**; the recovered database already occupied about 5 GB on disk. The
smoke-only temporary database retains its lower independent fixture limit.
A prior single-COPY spatial load hit the 1536 MiB cgroup limit and the backend
exited; OOMKilled/oom_kill remained false, so a kernel OOM kill is not claimed.
The loader now bounds individual COPY statements as well as INSERT batches.
Eight small database COPY tests and 14 pure contract/resource checks passed
before retrying. No constraints, geometry or original data were relaxed.
