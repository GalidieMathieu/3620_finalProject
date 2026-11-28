# PostgreSQL architecture audit ? November 15, 2026

**Stage 0 PASS; Stage 1 PASS_WITH_NONBLOCKING_LIMITATIONS.** The former artifact-role and instrument-vocabulary blockers are resolved through the additive [v1.1 contract](../../../contracts/sql_ready/v1_1/README.md). The original sealed catalog remains unchanged; the effective canonical implementation uses that catalog plus `schema_amendment.json` through `effective_catalog()`.

All 1,404 retained original/prepared artifacts were hash-verified. Supplemental manifests pin original publisher/dataset/release descriptors, the exact original ordered associations, canonical physical file hashes, and release-owned FK selections/counts. They are explicitly adapter attestations, not invented publisher manifests. Numerical, spatial, reference and relationship payloads use distinct prepared roles. Guards preserve numerical requirements and check finalization against live counts and source-link digests. Publication is prohibited for these table-file research releases.

The earlier audit counted 80 nominal numerical releases, but **44 contain no eligible scalar rows**. They retain their original metadata/artifacts and stay pending, without invented observations or numerical prepared roles. **36 numerical plus 43 other releases are eligible**, for 79 total. All 123 have supplemental manifests. FEMA's artifact-only reference does not become invented normalized risk facts.

The four instrument rows retain `listed_real_estate` (twice), `equity_us` and `equity_developed_ex_us`. Separate typed identity/tradability/research-restriction fields preserve the distinction between vendor fund references and French nontradable research universes. All current histories remain research-only. Existing raw and sealed SQL-ready values were not edited.

PASS: 7 offline audit tests and 10 current contract/resource regression tests; checksum/header/key/FK/composite-target/dependency checks; shared table/field/cardinality consistency across 50 diagrams. Official Mermaid parsing/rendering remains NOT RUN because the package is unavailable; this tooling limitation is nonblocking. The full 24-file, 6,669,881-row validation receipt is reused without reacquisition or source reprocessing.

The intended catalog retains 69 tables, with three business/forecast structures deferred and 66 active application/framework targets. Instrument identity additions support retained investment scenarios without enabling deferred trading/forecasting features. Application-owned tables are structural and receive no fabricated external rows.

Database execution later encountered a separate **host storage/Docker blocker**, not either original contract defect. See [the current handoff](../../database/FINAL_DATABASE_HANDOFF.md) for executed migration/test counts and partial import evidence. First-start Compose import is implemented and configuration-validated; complete execution remains unverified. No API-readiness claim is made.

## Live isolated schema reconciliation

The fresh low-memory schema now matches every active catalog column's type and
nullability, with validated constraints and valid/ready indexes. Framework-only
BigAutoField identity alignment is declared separately from the unchanged sealed
amendment. Forward migration 0012 fixes the payload-kind width. Registry and auth
ERD now reflect the measured bigint join IDs; the 50 local diagram checks pass.
Stage 2 passes with 38 total migrations/17 new and executed PostgreSQL tests.
Stage 3 remains blocked by host capacity, not schema defects. See
[latest handoff](../../database/FINAL_DATABASE_HANDOFF.md).
