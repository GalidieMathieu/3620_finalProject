# Architecture reconciliation

Resume update: physical reconciliation now passes for all 66 active targets in
a freshly migrated isolated database. The three framework auth join IDs retain
BigAutoField, documented in `framework_schema_alignment.json`, with matching
registry/auth ERD updates. Forward migration 0012 widens payload_kind to the
catalog's varchar(20). Native generic geometry notation is equivalent; native
SRID/eligibility guards stay active. Original catalog, SQL-ready bytes and
attestation amendment seals remain unchanged. See
[live schema evidence](runtime/low_memory_resume/applied_schema.json).

Both original blockers are resolved by [the versioned v1.1 contract](../../contracts/sql_ready/v1_1/README.md). The source catalog/manifest/CSV bytes and original release fingerprints remain sealed. The effective catalog is the immutable v1 baseline plus an additive amendment; instrument identities, research restrictions and payload-specific finalization are explicit.

123 supplemental manifests preserve actual source/dataset/artifact descriptors and verified release-owned row selections. There are 79 finalizable research releases: 36 numerical with scalar rows and 43 other payloads. The remaining 44 nominal numerical releases have no eligible scalar rows and are retained pending, not falsely finalized or discarded.

The four original asset classifications remain literal. Identity type, source tradability and usage restriction separate vendor product references from French nontradable research universes. No new publisher, source value, geometric relationship or forward assumption was invented.

Stage 1 currently passes with only the documented Mermaid parser tooling limitation. Later database work is blocked by host storage/Docker failure, not either original contract issue. See [the current handoff](FINAL_DATABASE_HANDOFF.md) for partial execution and unrun acceptance checks.
