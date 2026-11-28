# Canonical import results

## November 22, 2026 ? complete on the retained PostgreSQL volume

The canonical importer exited 0. Live reconciliation matched all **24 input
tables and 6,669,881 records**. This run reused 3,797,952 committed rows and
inserted 2,871,929 rows across the four remaining tables, with zero updates,
rejections or skips. The spatial row count was checked against the prior
exact reconciliation on the same volume.

Read-only SQL confirmed 123 completion ledger entries, 79 validated research
releases and 44 pending evidence-only releases. The import published no
releases. The main app handoff, a separate repeat import and the standalone
test suite were not run.

[Completion report](runtime/checkpoint_20261122/completed_import.json) ?
[Import monitor](runtime/checkpoint_20261122/resource_monitor.json)

## Earlier partial attempts

**BLOCKED by current host capacity; retained database recovered.** Live read-only
reinspection confirmed the 19-table checkpoint below, including 209,881 scalar
rows, zero spatial features and 123 pending releases. The spatial transaction
rolled back. All 38 migrations now apply to this retained target. A resume
attempt was refused before fact loading at 37.54 GiB free against the unchanged
40 GiB reserve. No new source rows were committed by that attempt. See
[recovery counts](runtime/import_resume/recovered_counts.json) and
[recovered schema](runtime/import_resume/applied_schema.json).

The controlled interruption after six metadata tables committed **5,668 rows** and finalized no releases. [interrupted_import.json](runtime/interrupted_import.json) records every table outcome. The retry confirmed exact reuse of all 5,668 rows and continued through table 19.

Last confirmed totals: **278,164 input rows committed across 19 table files**, including all **209,881 scalar observations**. Table 20's 3,519,788-feature spatial transaction was still in progress before the host reached zero free bytes. Its final outcome and all later tables cannot currently be inspected. There is no completed `import_retry.json` result and no completed finalization/NOOP report. Last confirmed finalized release count: zero. Do not interpret the 6,669,881 input total as the imported total.

The remaining 6,391,717 input rows across five files are unconfirmed. No row was intentionally rejected, skipped or modified to fit a schema. Source files and 123 release fingerprints remain preserved; 44 zero-scalar releases have the explicit retained-pending disposition, not fabricated observations. Supplemental finalization associations and 79 eligible finalizations have not been certified in the live target.

The real-data run exposed an adapter NULL-token mismatch before any table from that attempt committed. It was corrected to the actual manifest token (one backslash plus N), and focused tests passed against that real contract. The subsequent spatial failure was a resource outage, not evidence that source geometry should be repaired, rounded or discarded.

Complete current per-table results, rejection counts and release finalization totals require Docker recovery and a successful retry/reconstruction. See [EXECUTION_STATUS.json](EXECUTION_STATUS.json) and [the reproduction guide](DATABASE_REPRODUCTION_GUIDE.md).
