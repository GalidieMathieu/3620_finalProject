# Django model implementation

Current verification: all 56 domain models match the migrated isolated schema;
the 17 new migrations (including payload_kind width alignment 0012) applied
successfully. No model drift remains. The retained partially imported database
still has its older graph and has not been reopened. See
[migration validation](MIGRATION_VALIDATION.md) for the new execution evidence.

43 models were added: 16 Market Data, 19 Customer and eight Simulation. Existing Market Data remains 13 core models plus the extensions, for 29; domain total is 56. The three deferred business/cashflow/forecast models were not created. DataSource, MarketDataset, DatasetRelease and ReleaseArtifact were reconciled without replacing default auth.User or changing historical migrations.

Explicit fields, tables, PKs, native/composite owner/property FKs, natural keys, checks and useful indexes implement the accepted catalog. Financial fields retain exact Decimal precision. Native geometry uses a custom GeoDjango field that preserves source SRIDs without implicit transformation; analysis geometry requires explicit EPSG:26912 input. Invalid source geometry can be retained. Private ownership and sealed/finalized immutability have PostgreSQL guards; source property eligibility remains false.

JSON limits match the field-specific catalog bounds; exact/open-ended/unreported bedroom semantics are distinct. New instrument fields separate asset class from identity type, source tradability and research restrictions. SQL database defaults are explicit in the latest forward migrations. No customer records or simulation calculations were fabricated.

The initial nine new migrations applied and the 103-test suite passed. Later bounds additions passed 19 focused tests in a disposable test database. Current source has 16 new migrations total; the remaining target migrations, including the newest database-default state, require execution after Docker recovery. Do not claim the entire current source graph is applied or tested. [EXECUTION_STATUS.json](EXECUTION_STATUS.json) lists every new migration.
