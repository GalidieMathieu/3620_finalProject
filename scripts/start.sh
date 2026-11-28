#!/usr/bin/env bash
set -euo pipefail
# Keep literal Linux container arguments (for example /imports) intact in Git Bash.
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
"${NORTHSTAR_PYTHON:-python}" scripts/docker_resources.py --preflight --output .cache/docker-resource-audit/preflight.json

compose_args=(up -d --wait --wait-timeout "${NORTHSTAR_START_TIMEOUT_SECONDS:-7200}")
if [[ "${1:-}" == "--no-build" ]]; then
    compose_args+=(--no-build --pull never)
elif [[ $# -eq 0 ]]; then
    : # Compose reuses existing images; build only if an image is missing.
elif [[ "${1:-}" == "--build" && $# -eq 1 ]]; then
    compose_args+=(--build)
else
    echo "Usage: bash scripts/start.sh [--no-build|--build]" >&2
    exit 2
fi
docker compose "${compose_args[@]}"
echo "Core services ready; synchronizing local prepared datasets"
if ! docker compose --profile ops run --rm --no-deps market-sync python manage.py market_sync_prepared --root /imports --publish --trigger startup; then
    echo "WARN: prepared-data sync failed; core services remain running and prior publications are preserved" >&2
fi
