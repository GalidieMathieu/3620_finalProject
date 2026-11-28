# ORM verification

PASS: executed synthetic PostgreSQL tests cover financial precision, owner boundaries, native geometry retrieval without SRID transformation, invalid-geometry preservation and classification constraints. They do not establish full real-data ORM acceptance.

NOT RUN: representative ORM checks against the completed canonical database. Some actual source observations are committed, but the full import and Docker service are unavailable. `market_verify_tables` now compares native municipality identities and housing, rent, CPI, mortgage, restricted-return and bedroom-summary values/dates/units/metadata to the source files. No result is claimed until that command executes successfully.

The handoff does not contain eligible Treasury daily/snapshot scalar facts or individual advertised-listing facts. Those original inputs remain retained artifacts. Rental source summaries do not become executed leases or a joint property-type/bedroom cube. Research proxies are not forward investment assumptions; table-file releases cannot be published by B2 startup.
