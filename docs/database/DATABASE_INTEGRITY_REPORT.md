# Integrity report ? partial execution

Current schema/fixture validation: PASS. The fresh bounded smoke database
passed 112 tests, followed by 26 focused tests after the final width migration.
Every active column type/nullability matches the effective catalog; all physical
constraints and indexes are valid. Synthetic precision, ownership, SRID,
finalization, transactional COPY and optimized-index behavior passed.
This does not establish integrity of the interrupted real import, which remains
uninspected. See [schema evidence](runtime/low_memory_resume/applied_schema.json).

The initial PostgreSQL/PostGIS 103-test suite passed, covering existing B2 invariants and new owner, decimal, native-SRID, invalid-geometry retention, payload-specific finalization and index behavior. A later focused 19-test suite passed declared JSON limits, strict bedroom/identity semantics and transactional COPY checks. These tests use synthetic rows in separate disposable Django databases.

The real import performed exact key/value comparisons and database constraint checks for each of the first 19 committed files (278,164 rows, including 209,881 scalar observations). The six-table interruption/retry reused 5,668 identical rows. Native geometry comparisons use EWKB, rather than bounding-box equality. All input bytes are hash-checked while COPYing; NULL and empty text remain distinct.

**Complete imported-data integrity: NOT RUN.** The spatial transaction outcome, later relationships, full orphan/constraint reconciliation, all native geometry validity/SRID results, complete source-link finalization and real-data ORM results remain unconfirmed after host storage exhaustion. Do not claim PASS for the completed database.

`market_verify_tables` now implements read-only whole-database FK/count/guard checks, source-value ORM comparisons and PostGIS validity/intersection/containment queries. It has not been executed. Native curved-type GEOS limitations and retained invalid shapes are reported without repairs or property approval. See [EXECUTION_STATUS.json](EXECUTION_STATUS.json).
