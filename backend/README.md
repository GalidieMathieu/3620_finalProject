# Django backend — through Phase B2

Django 5.2 LTS, DRF and psycopg use environment-supplied PostgreSQL configuration.
There is no SQLite fallback. `customer` and `simulation` remain empty applications.
`market_data` implements the approved 13 entities with three PostgreSQL migrations,
54 declared constraints, six query indexes and database integrity guards.
See [`apps/market_data/README.md`](apps/market_data/README.md).
The local prepared-data importer and atomic publication service are documented in
[`apps/market_data/IMPORTER.md`](apps/market_data/IMPORTER.md).

- `GET /api/health/`: public liveness; no database or datasets required.
- `GET /api/ready/`: database readiness (`SELECT 1`); returns 503 on connection failure.
- Compose runs built-in migrations in a separate job before starting the API.

From the project root:

```bash
docker compose exec -T api python manage.py check
docker compose exec -T api python manage.py test -v 2
docker compose run --rm migrate
docker compose run --rm market-sync
docker compose exec -T api python manage.py market_status --all
```

The five operational tests need no database. The 91 Market-data tests cover file/
geography validation and integration against an isolated PostgreSQL test database.
The suite verifies constraints, publication
commits, concurrent importing/publication, secure contract validation, exact values,
idempotency, independent failures and migration reversal/reapplication.
Actual stack connectivity and persistence are also available through
`python scripts/check_f0.py --restart-persistence`.
See the root README and the F0/B1/B2 validation reports for actual results.
