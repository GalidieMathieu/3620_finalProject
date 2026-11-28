"""Create verified supplemental metadata without changing sealed input files."""
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'backend'))
from apps.market_data.table_files.attestation import build

if __name__ == '__main__':
    result = build(root)
    (root / 'docs/database/CONTRACT_RECONCILIATION.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print('Contract reconciliation:', result['status'], 'releases:', len(result['releases']))
