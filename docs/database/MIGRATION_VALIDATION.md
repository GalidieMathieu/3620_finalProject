# Migration validation

## Current resume result: PASS

The isolated `northstar_smoke` database applied the complete graph from empty
storage: **38 migrations total, including all 17 new migrations**. The retained
interrupted database was not started or modified. A repeat migrate reported no
pending changes; `makemigrations --check --dry-run` reported no model drift.
The 112-test suite passed before the final width alignment; 26 focused
foundation/COPY/migration tests passed again after migration 0012.

Live read-only introspection compared every active catalog column's type and
nullability: PASS after widening dataset payload_kind to varchar(20), retaining
the framework's three BigAutoField join identities, and recognizing equivalent
generic native-geometry notation. All physical constraints are validated and
all indexes are valid/ready. There are 66 application/framework tables plus
PostGIS-owned spatial_ref_sys and two topology tables, in two user-visible
schemas (public and topology). PostGIS transformation/containment checks pass.

Evidence: [applied schema](runtime/low_memory_resume/applied_schema.json),
[execution logs](runtime/low_memory_resume/execution.json) and
[post-alignment tests](runtime/low_memory_resume/post_alignment_tests.log).
The earlier account below describes the retained target, not this fresh check.

Nine new migrations were applied successfully to the fresh `northstar-foundation-test` PostGIS database before import. All three original Market Data migrations were retained. Fresh Django test databases also reconstructed that graph. The full 103-test suite passed, including legacy migration reversal/reapply, exact precision and concurrency/publication guards.

Testing found that GeoDjango did not create the intended partial geometry index. Forward migration 0008 repairs the physical index and strengthens exact source/prepared attestation checks. Existing migration tests were updated to restore the full current graph instead of leaving later tests on the former 0003 endpoint; all their precision/rollback assertions remain.

Additional forward migrations implement field-specific JSON bounds, strict nullable bedroom semantics, research-universe identity constraints and SQL defaults. The bounds graph passed the later focused 19-test suite in a disposable test database. The latest default migrations and final target graph remain NOT RUN because the host drive filled and Docker became unavailable. Sixteen new migration files now exist; do not equate created files with executed target migrations.

Django system checks and `makemigrations --check --dry-run` passed before those later additions. Final current-source checks must be repeated after recovery. A pre-import isolated SQL checkpoint and original source ZIP are recorded in [RECOVERABLE_CHECKPOINT.json](RECOVERABLE_CHECKPOINT.json); dumps stay in ignored local cache and contain no customer records.
