# Schema changelog

## November 15, 2026 — acceptance-gated database foundation audit

Added a reproducible read-only audit and complete table/file inventories. Found unresolved table-file release finalization and instrument taxonomy contracts. Stage 1 is BLOCKED; no models, migrations, physical tables, constraints, canonical catalog definitions, source files, table files or compatibility bundle were changed.

Recorded current retained/deferred feature interpretation in [ARCHITECTURE_AUDIT.md](ARCHITECTURE_AUDIT.md). Existing ERD columns and relationships passed local consistency checks and remain preserved. Official Mermaid parsing was not executed. The sealed schema catalog remains SHA256 `c9063b308f1d2a940d409ceffcc07a7511e6f061725a965711eb43bb266c9ae7`.

This entry records audit findings, not a migration or a declaration that proposed schemas are implemented. Resolve the two contracts and rerun the gate before starting Stage 2.

## November 15, 2026 ? contract repair and acceptance-gated implementation

The v1.1 supplemental contract preserves the sealed v1 inputs while adding verified source/release/prepared-file attestations and typed instrument identity/tradability/research restrictions. Original classifications remain literal. There are 36 eligible numerical and 43 other payload releases; 44 zero-scalar numerical evidence releases remain pending. Stage 1 passes with the documented Mermaid tooling limitation.

Added 43 retained models and 16 forward migration files; original three Market Data migrations remain unchanged. Nine new migrations applied to the isolated target before import; later bounds/default additions require the final current graph and full-suite verification. The earlier full 103-test suite and later focused 19-test suite passed. A forward migration repairs the physical partial GiST index, and source NULL handling matches the actual sealed token.

The canonical import committed 19 files / 278,164 rows before host storage exhaustion. Its spatial transaction and all finalizations remain unconfirmed while Docker returns HTTP 500. First Compose startup now includes canonical import after migrations and before API startup; configuration passed, full startup execution did not run. No API/simulator/customer-record work or source acquisition was added. Read the current database handoff rather than treating the earlier blocked audit as the current contract status.

## November 15, 2026 ? low-memory schema gate completed

Fresh isolated reconstruction applied all 38 migrations, including 17 new
forward migrations, and physical inspection passes for all 66 active targets.
Migration 0012 safely widens dataset payload_kind to varchar(20). The three
framework auth join IDs remain bigint under configured BigAutoField; an
independent framework alignment document and matching registry/auth ERD updates
record this without changing sealed source/attestation contracts. Generic native
geometry spelling is normalized in the inspector; SRID guards remain active.
The 112-test suite passed before the width change; 26 focused foundation/COPY/
migration tests passed afterward. Real import remains blocked by 30.6 GiB host
headroom against the 40 GiB reserve. No retained volume was opened or modified.
