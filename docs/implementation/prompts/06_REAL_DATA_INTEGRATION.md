# Codex — B6: Real-data integration using ALREADY BUNDLED source packet

The user has supplied all verified source research data inside this project at `data/` (originally `Northstar_Phase1_Phase2_Verified.zip`). Do NOT request that archive again. Do NOT re-download Zillow, FRED, FHFA, Census or GIS. Read the updated `data_pipeline/README.md`, `contracts/v1/`, quality reports, actual v1 exports under `market_import_drop/` and source docs.

**Precondition:** F0, B1 and B2 passed tests. Valid `northstar-prepared-data/v1` manifest and 19-column `market-observations/v1` exports must already exist (from a later corrected package or offline bridge B1.5). Without these, do not import original research CSVs directly or mark integration PASS.

- Validate every actual input file SHA, complete snapshot, source definition, calendar period, release lineage and separate scope, compare actual nonmissing counts against source QA.
- Run against real PostgreSQL; import complete validated datasets independently. Keep tax-area data blocked, boundary/parcel warnings and local-vs-national labels intact; prevent tiny seams from hiding Salt Lake City, Lehi, Draper in relevant city history display.
- Repeat unchanged import and two supported starts => NOOP; invalid corrected candidate cannot replace existing active; test rollback/new corrected release with controlled fixtures, not fabricated official observations.
- Inspect pgAdmin connection, Docker startup, database persistence and backup/restore of DB and artifact storage. Record actual imported datasets, row counts, release IDs, invalid records and tests.
- Never claim publication, import idempotence, Docker runtime or real-data readiness without execution evidence.
