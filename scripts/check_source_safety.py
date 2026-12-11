"""Small secret/data/config guard; reports locations, never secret values."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRET_PATTERNS = [
    # Require actual key material, not the importer's defensive marker literal.
    re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----\s+[A-Za-z0-9+/=\r\n]{32,}'),
    re.compile(r'\bgh[pousr]_[A-Za-z0-9]{30,}\b'),
    re.compile(r'\bAKIA[A-Z0-9]{16}\b'),
    re.compile(r'\bsk-(?:proj-)?[A-Za-z0-9_-]{40,}\b'),
]


def scan_text(text: str) -> bool:
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def main() -> int:
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    files = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT).decode().split('\0')
    errors = []
    for name in tracked:
        if name.startswith(('data/raw/', 'data/prepared/', 'market_import_drop/')) or Path(name).name == '.env':
            errors.append(f'{name}: sensitive local data/config tracked')
    for name in sorted(set(files)):
        path = ROOT / name
        if path.suffix not in {'.py', '.ts', '.tsx', '.js', '.mjs', '.toml', '.yaml', '.yml', '.json', '.md', '.sh', '.ps1'} or not path.is_file():
            continue
        if path.stat().st_size > 2_000_000:
            continue
        if scan_text(path.read_text(encoding='utf-8', errors='replace')):
            errors.append(f'{name}: possible credential material (value redacted)')
    settings = (ROOT / 'backend/config/settings.py').read_text(encoding='utf-8')
    if re.search(r'^DEBUG\s*=\s*True\b', settings, re.M):
        errors.append('backend/config/settings.py: unconditional DEBUG enabled')
    for middleware in ['CsrfViewMiddleware', 'AuthenticationMiddleware', 'SecurityMiddleware']:
        if middleware not in settings:
            errors.append(f'backend/config/settings.py: missing {middleware}')
    for error in errors:
        print(f'FAIL: {error}')
    if not errors:
        print('PASS: narrow source secret/data/config checks; not a full security audit.')
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
