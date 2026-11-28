#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."

docker compose up -d --build

echo "Northstar core services requested; inspect docker compose ps for readiness."
# This reference detects the command only after B2, but Codex must verify it works
# against the real application before enabling automatic import in its final script.
if docker compose exec -T api python manage.py help market_sync_prepared >/dev/null 2>&1; then
  if docker compose run --rm market-sync; then
    echo "market-sync completed (see per-dataset log for PUBLISHED/NOOP)."
  else
    echo "WARNING: market-sync failed; core services remain running." >&2
  fi
else
  echo "SYNC_NOT_IMPLEMENTED: no prepared-data import attempted." >&2
fi
