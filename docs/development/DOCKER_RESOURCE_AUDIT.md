# Docker resource audit — November 15, 2026

Northstar is configured for an 8 GB host with a 4 GB WSL2 ceiling. Docker
recovered after the approved launch. The full application/import has **not**
been certified under these limits. Heavy tests and the 6.67-million-row import
were not run. No existing container, image, cache, volume or dataset was deleted.

Windows reported 16,929,980,416 physical bytes (15.77 GiB), 15.77 GiB usable and
6.73 GiB available before Docker started; the owner reports an effective 8 GB
budget, which governs this configuration. After Docker startup, available
Windows RAM was about 4.05 GiB. There are 12 logical host CPUs. These are
snapshots, not peak measurements or evidence of the reported hardware issue.
C: had 38,532,489,216 bytes free (35.89 GiB) after startup.

Docker Desktop uses WSL2, Engine 24.0.7, Compose 2.23.3, Linux overlay2 and
cgroup v1. Both Docker distributions were stopped at initial audit. After
launch, Engine reported 2 CPUs and 4,111,699,968 bytes usable memory (3.83 GiB),
confirming the approved global limit took effect. `%UserProfile%\.wslconfig`
did not exist; it was created after explicit approval, so no previous file
needed backup. Docker Desktop settings were left unchanged. Its legacy
settings.json reports memoryMiB=2048, cpus=12, swapMiB=1024 and diskSizeMiB=65536;
these are saved Desktop fields, **not effective WSL resource limits**.

The only existing container is `northstar-foundation-test-db-1`, exited with
code 255 after the earlier interruption, restart count 0, OOMKilled=false. It
has no old container memory/CPU limits and was left stopped. No active importer,
main Northstar container or unrelated container was present. Its 14.4 GB volume
and all 16 Docker volumes remain. Absence of current main containers does not
prove anything about historical data removal by other actors.

The stopped database's saved postgresql.conf has max_connections=100 and
shared_buffers=128MB. work_mem=4MB, hash_mem_multiplier=2,
maintenance_work_mem=64MB, autovacuum_work_mem=-1 and temp_file_limit=-1 are
commented defaults. These are file observations, **not live SHOW results**.
Live database sizes, WAL/temp breakdown and effective settings could not be
queried without restarting the interrupted test database. We did not do that.

Storage is dominated by 16.69 GB build cache, 15.79 GB volumes (including the
14.4 GB test database), and 7.016 GB images. The data VHDX has an actual Windows
allocation of 52,917,436,416 bytes (49.28 GiB), not 100 GB. Linux reports a
roughly 1 TB filesystem capacity, with 44,022,028 KiB used. Dynamic VHD allocation,
filesystem usage and Docker's category accounting measure different things.
The earlier disk-full import plausibly left expanded VHD capacity/free blocks;
this is an inference, not a measured attribution of every byte.

Validation performed:

| Check | Result |
| --- | --- |
| Docker launch/info, WSL list, ps, stats, system df -v | PASS; no active containers at final snapshot |
| Effective 4 GB / 2 CPU global settings | PASS, engine values above |
| Main Compose including admin/ops profiles | PASS, rendered by installed Compose |
| Isolated Compose including tools profile | PASS, rendered by installed Compose |
| Focused pure contract/resource regressions | PASS, 12 tests in 0.027 seconds |
| Changed Python syntax | PASS |
| Django check, current backend mounted read-only in existing image | PASS; 384 MiB cap, no network/database, zero issues |
| Local Python Django check | FAIL: Django not installed in local Python environments; container check above succeeded |
| Import preflight | PASS safeguard: correctly rejected 35.89 GiB free against 40 GiB requirement |
| PostgreSQL health/connection, migrations and record counts | NOT RUN; existing interrupted database kept stopped |
| Small COPY/idempotency/peak workload under new settings | NOT RUN; Docker testing remains deferred |
| Full import, restart/reconstruction and first-start import | NOT RUN; storage safeguard blocks continuation |

Raw local command receipts are in `.cache/docker-resource-audit/`; the portable
inventory and settings are linked from [storage inventory](DOCKER_STORAGE_INVENTORY.md)
and [optimization changes](DOCKER_OPTIMIZATION.md). The temporary offline-check
container was removed on exit; every pre-existing container was preserved.

The previous database work remains partial: last confirmed 19 input tables,
278,164 committed rows and zero finalized releases. Docker recovery alone
does not establish the outcome of the interrupted spatial transaction. Its
volume was not opened, reset or repaired during this audit.

## Subsequent owner-authorized database resume

The later database request resumed small-fixture integration verification. A
separate 512 MiB tmpfs database passed migrations and 112 tests, plus 26 focused
tests after width alignment. Sampled combined container usage peaked at 625.3
MiB; these samples do not predict full-import resource use. The temporary DB
was stopped afterward, OOMKilled=false, with the retained volume untouched.
Full import remains blocked: resume host free space was 30.57 GiB. The historical
NOT RUN entries above remain the original audit snapshot; see the
[latest validation](../database/VALIDATION_EXECUTION.md) for current results.
