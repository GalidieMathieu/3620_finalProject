#!/usr/bin/env bash
set -euo pipefail
# Keep literal Linux container arguments (for example /imports) intact in Git Bash.
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
if [[ ! -f .env ]]; then
    echo 'Missing .env. Rename .env.example to .env, or run cp .env.example .env, then start again.' >&2
    exit 1
fi
compose_args=(up -d --wait --wait-timeout "${NORTHSTAR_START_TIMEOUT_SECONDS:-7200}")
build_option=
sync_prepared=false
for option in "$@"; do
    case "$option" in
        --build|--no-build)
            if [[ -n "$build_option" ]]; then
                echo "Choose one build option." >&2
                exit 2
            fi
            build_option="$option"
            ;;
        --sync-prepared) sync_prepared=true ;;
        *) echo "Usage: bash scripts/start.sh [--no-build|--build] [--sync-prepared]" >&2; exit 2 ;;
    esac
done
case "$build_option" in
    --no-build) compose_args+=(--no-build --pull never) ;;
    --build) compose_args+=(--build) ;;
esac
if "$sync_prepared"; then
    "${NORTHSTAR_PYTHON:-python}" scripts/docker_resources.py --preflight --output .cache/docker-resource-audit/preflight.json
fi
docker compose "${compose_args[@]}"
echo 'The example is available at http://localhost:5173/example without installing research data.'
if "$sync_prepared"; then
    echo "Core services ready; synchronizing local prepared datasets"
    if ! docker compose --profile ops run --rm --no-deps market-sync python manage.py market_sync_prepared --root /imports --trigger manual; then
        echo "WARN: prepared-data sync failed; core services remain running and prior publications are preserved" >&2
    fi
fi
