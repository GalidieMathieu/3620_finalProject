#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/data_pipeline"
# OFFLINE by default: verify the existing verified input sources; never --collect on startup.
python -m northstar_data.cli --root "$ROOT"
python -m pytest -q
