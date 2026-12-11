# Django backend

Trace owning services, serializers, routes and tests for API changes. Scope nested
private resources, replay and writes to the authenticated owner. Preserve Decimal
serialization. For security changes consult docs/ai/SECURITY_MODEL.md.

Use isolated PostGIS for ORM and migration tests. For schema changes, consult the
canonical ERDs and database-migration-safety for locks, backfills and recovery.
See docs/ai/CODE_QUALITY.md for applicable commands.
