"""Prepare verified acquired sources offline; intentionally separate from application sync."""

import argparse
import json
from pathlib import Path

from northstar_data.export_bridge.common import ExportError
from northstar_data.preparation.build import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--root', type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument(
        '--staging', type=Path, help='Sealed D1 directory; defaults to project staging'
    )
    parser.add_argument(
        '--source-snapshot',
        type=Path,
        help='Rebuild from permanent promoted originals, with no staging dependency',
    )
    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='Verify existing file workflow without writing outputs',
    )
    args = parser.parse_args()
    if args.staging and args.source_snapshot:
        parser.error('Choose staging or a permanent source snapshot')
    try:
        result = build(
            args.root, args.staging, args.source_snapshot, args.validate_only
        )
    except ExportError as error:
        raise SystemExit('D2 FAILED: ' + str(error)) from None
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
