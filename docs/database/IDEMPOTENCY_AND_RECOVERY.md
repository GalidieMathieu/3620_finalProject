# Idempotency and recovery

Resume update: all 112 small-fixture tests passed under the low-memory settings;
26 focused tests passed after migration 0012. The optimized COPY/index path,
exact-key retries, conflicting-value rejection, natural-key rollback and current
artifact receipt behavior are now executed, rather than pending tests. Fresh
schema reconstruction and repeat migrations pass. The retained real-data
database remains stopped; complete-release NOOP/persistence/reconstruction still
require the real import and remain NOT RUN. Docker is available again.

PASS: the four executed COPY tests checked corrupted hashes, natural-key rollback, exact-value conflicts and duplicate-free retries using synthetic data. PASS: the controlled real-data interruption after six files retained 5,668 rows, and the subsequent retry reused every one with exact key/value reconciliation.

NOT RUN: a complete 24-file repeat import/NOOP, complete finalized-release recovery, restart persistence and empty-database reconstruction of all canonical data. The newer bulk path rebuilds only non-constraint indexes and batches INSERTs; its new dedicated integration test did not complete before Docker failed. Essential PK/unique/FK/check/lifecycle constraints stay enabled.

The C: drive reached zero free bytes during spatial loading; subsequent Docker and WSL control requests failed. Current transaction state cannot be inspected, and an isolated-container stop was not confirmed. No unrelated container/volume cleanup or global Docker restart was performed. Only this turn's unsealed interrupted attestation output was removed; original data and checkpoints remain intact.

After adequate host space and Docker recovery, stop only this task's labelled containers, inspect the isolated target, apply/test the latest graph and retry or reconstruct that disposable target. Never reset an existing valuable database or unrelated persistent volume. The adapter checks space before a new load and retains source-verification metadata in its own artifact volume for safe retries; completed snapshots use a read-only NOOP verification path.
