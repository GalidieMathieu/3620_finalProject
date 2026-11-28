import argparse
import json
from pathlib import Path

from .build import build_bundle
from .validation import validate_bundle


def main():
    parser = argparse.ArgumentParser(
        description='Export existing local research data to the approved v1 contract, offline.'
    )
    parser.add_argument(
        '--root', type=Path, default=Path(__file__).resolve().parents[3]
    )
    parser.add_argument(
        '--output',
        type=Path,
        help='Separate output directory within the repository; default market_import_drop/',
    )
    parser.add_argument('--validate-only', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    output = (args.output or root / 'market_import_drop').resolve()
    result = (
        validate_bundle(output, root)
        if args.validate_only
        else build_bundle(root, output)
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
