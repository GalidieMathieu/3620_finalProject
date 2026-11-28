#!/usr/bin/env python3
"""Retired D2 phase command; see the canonical consolidated file handoff."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
message = (
    "RETIRED: legacy D2 orchestration does not run against consolidated data. "
    "No validation, database operation or report rewrite was performed.\n"
    "Current read-only file check: python -B data_pipeline/consolidate.py validate\n"
    "Handoff: docs/data/POSTGRESQL_HANDOFF.md\n"
    "Original script: data/archive/processing_code/d2/" + Path(__file__).name
)
if __name__ == '__main__':
    print(message)
    raise SystemExit(0 if any(arg in ('-h', '--help') for arg in sys.argv[1:]) else 2)
