#!/usr/bin/env bash
set -euo pipefail

# From the repository root after Codex adapts/installs the templates.
docker compose up -d --build

echo "Northstar core services started. Checking all supplied prepared datasets..."
if docker compose run --rm --no-deps market-sync; then
  echo "Prepared-data sync finished; see market status for per-dataset results."
else
  echo "WARNING: Prepared-data sync failed or is not implemented yet. Core services remain running." >&2
  echo "Check: docker compose logs api; or run: docker compose run --rm market-sync" >&2
fi
