#!/usr/bin/env python3
"""Local-only consolidation commands; never invokes a database or collector."""

import argparse
import csv
import json
from pathlib import Path
from northstar_data.consolidation import storage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--root', type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument(
        'action',
        choices=[
            'inventory',
            'copy',
            'build',
            'finalize',
            'lineage',
            'validate',
            'retire',
            'finish',
            'references',
        ],
    )
    args = parser.parse_args()
    root = args.root.resolve()
    if args.action in ('inventory', 'copy', 'retire'):
        inventory = storage.inventory(root)
        ledger = root / 'docs/data/DATA_RELOCATION_MANIFEST.csv'
        if ledger.exists():
            with ledger.open(encoding='utf-8', newline='') as f:
                rows = list(csv.DictReader(f))
        else:
            rows = storage.plan(root, inventory)
        if args.action == 'copy':
            storage.copy_verify(root, rows)
            print(
                'Source folders / unique raw content objects:',
                storage.source_docs(root, rows),
            )
        elif args.action == 'retire':
            result = json.loads(
                (root / 'docs/data/SQL_READY_VALIDATION.json').read_text()
            )
            manifest = json.loads(
                (root / 'data/sql_ready/v1/manifest.json').read_text()
            )
            if (
                result['errors']
                or result['status'] != 'PASS'
                or manifest['file_validation_status'] != 'PASS'
            ):
                raise SystemExit('Refusing retirement: SQL file validation failed')
            for entry in manifest['files']:
                if storage.sha(root / entry['file']) != entry['sha256']:
                    raise SystemExit('Refusing retirement: validated export changed')
            storage.retire(root, rows)
        print(args.action, 'accounted files:', len(rows))
    elif args.action == 'lineage':
        from northstar_data.consolidation.lineage import enrich

        enrich(root)
        print('Original-source lineage and archive duplicates reconciled')
    elif args.action == 'references':
        from northstar_data.consolidation.reference_exports import project
        from northstar_data.consolidation.validation import validate
        from northstar_data.consolidation.lineage import seal_fingerprints

        project(root)
        result = validate(root)
        print(result)
        if result['errors']:
            raise SystemExit(1)
        seal_fingerprints(root)
        receipt_path = root / 'docs/data/REFERENCE_PROJECTION_RECONCILIATION.json'
        receipt = json.loads(receipt_path.read_text())
        receipt['status'] = 'PASS'
        receipt['full_contract_receipt'] = 'docs/data/SQL_READY_VALIDATION.json'
        storage.dump(receipt_path, receipt)
    elif args.action == 'finish':
        from northstar_data.consolidation.finish import finish

        print(json.dumps(finish(root), indent=2))
    else:
        from northstar_data.consolidation.build import build, finalize
        from northstar_data.consolidation.validation import validate

        if args.action == 'build':
            pointer = root / 'data/sql_ready/v1/manifest.json'
            if pointer.is_file():
                current = json.loads(pointer.read_text())
                if (
                    current.get('source_lineage_finalized')
                    and current.get('file_validation_status') == 'PASS'
                ):
                    if (
                        storage.sha(root / current['schema_catalog'])
                        != current['schema_catalog_sha256']
                    ):
                        raise SystemExit(
                            'Canonical schema changed; review the existing sealed handoff'
                        )
                    if all(
                        storage.sha(root / x['file']) == x['sha256']
                        for x in current['files']
                    ):
                        print(
                            'NOOP: existing sealed, validated table files reused; no preparation repeated'
                        )
                        return
                    raise SystemExit(
                        'Existing sealed SQL-ready file changed; investigate before replacing it'
                    )
            build(root)
        elif args.action == 'finalize':
            finalize(root)
        result = validate(root)
        print(result)
        if result['errors']:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
