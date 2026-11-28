# Database foundation handoff ? November 15, 2026

**Stage 1: PASS_WITH_NONBLOCKING_LIMITATIONS. Stage 2: PASS. Stage 3: BLOCKED.**
Northstar is **BLOCKED** for the requested completed Django API handoff because
the real canonical import and final real-data checks are incomplete. Docker is
working with the approved 4 GB RAM, 2 CPU and 1 GB swap WSL limits.

| Area | Verified result |
| --- | --- |
| Architecture | All 24 files / 6,669,881 input rows accounted for; no critical contract blockers |
| Models | 43 added, four existing models modified; 56 domain models total |
| Migrations | 17 new forward migrations; fresh isolated graph applies all 38 total migrations |
| Physical schema | 66 application/framework tables; 67 public tables including spatial_ref_sys, plus two PostGIS topology tables |
| Model drift | None; check and makemigrations dry run pass |
| Tests | 112 PostgreSQL tests PASS; 26 focused tests PASS after final width alignment; overlapping, not additive |
| Low-memory validation | Sampled combined container maximum 625.3 MiB; temporary DB stopped afterward |
| Real import | Last confirmed 19 files / 278,164 committed rows, including 209,881 scalar observations |
| Releases | 18 sources / 123 input releases; 79 eligible finalizations, 44 pending evidence-only; zero finalizations last confirmed |
| Full real-data integrity, ORM, release NOOP and persistence | NOT RUN |

The retained interrupted database was kept stopped and unmodified throughout
this resume. The successful schema/test runs used a separate 512 MiB RAM-backed
database with no persistent database volume. Its synthetic facts are not market
data. Its final schema was inspected read-only and the temporary DB was stopped
to release memory. The original three Market Data migrations and sealed
catalog/manifest hashes remain unchanged; no acquisition/preparation ran.

Live reconciliation found and repaired a payload_kind varchar width mismatch
with forward migration 0012. The three framework-owned auth join IDs remain
BigAutoField, documented separately in framework_schema_alignment.json, without
changing the existing amendment or supplemental attestation seals. Generic
native geometry type notation is normalized without changing geometry or SRID
guards. All active catalog column types/nullability now match; all physical
constraints and indexes are valid. Synthetic PostGIS transform/containment pass.
Official Mermaid rendering remains unavailable; 50 local diagram checks pass.

**Capacity blocker:** the host had 30.57 GiB free at resume, below the 40 GiB
initial import reserve. No override, Docker cleanup, volume reset or full import
was performed. The prior large spatial transaction outcome remains uninspected.
Free another 10?15 GiB or identify an appropriate drive before planning the next
large run; capacity still requires monitoring because 40 GiB is a reserve, not
a proven upper bound on all database/WAL/staging growth.

The default Compose startup still implements
`db -> migrate -> canonical-import -> api -> frontend` using read-only input
mounts. First-start execution and full data population remain **unverified**;
the Windows startup wrapper now checks host capacity before starting services.
No APIs, UI workflows, customer records or simulator were implemented.

Resume with [the reproduction guide](DATABASE_REPRODUCTION_GUIDE.md). Evidence:
[applied schema](runtime/low_memory_resume/applied_schema.json),
[test execution](runtime/low_memory_resume/execution.json),
[post-alignment tests](runtime/low_memory_resume/post_alignment_tests.log),
[resource summary](runtime/low_memory_resume/summary.json), and
[current execution status](EXECUTION_STATUS.json). Real import checkpoints are
in [IMPORT_RESULTS.md](IMPORT_RESULTS.md).
