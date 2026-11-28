#!/usr/bin/env python3
"""Exercise available startup wrappers with missing, invalid and unchanged local input.

Requires built images, running core services and an already published real bundle.
Only audit/check timestamps may change. No synthetic observations are imported.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = '''
import os, json
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from apps.market_data.models import DataArtifact, DatasetRelease, DatasetPublication, Geography, MarketObservation, MarketSeries, PublicationEvent
from django.contrib.auth.models import User, Group
print(json.dumps({
 'counts': {m.__name__: m.objects.count() for m in (DataArtifact, DatasetRelease, Geography, MarketObservation, MarketSeries, PublicationEvent)},
 'active': list(DatasetPublication.objects.order_by('dataset_id').values_list('dataset_id', 'active_release_id')),
 'auth': [User.objects.count(), Group.objects.count()],
}, sort_keys=True))
'''


def inventory():
    result = subprocess.run(
        ['docker', 'compose', 'exec', '-T', 'api', 'python', '-c', INVENTORY],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def main():
    wrappers = []
    powershell = shutil.which('powershell') or shutil.which('pwsh')
    if powershell:
        wrappers.append(
            (
                'PowerShell',
                [
                    powershell,
                    '-NoProfile',
                    '-ExecutionPolicy',
                    'Bypass',
                    '-File',
                    str(ROOT / 'scripts/start.ps1'),
                    '-NoBuild',
                ],
            )
        )
    git_bash = (
        Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Git/bin/bash.exe'
    )
    bash = str(git_bash) if git_bash.exists() else shutil.which('bash')
    if bash:
        wrappers.append(('Bash', [bash, 'scripts/start.sh', '--no-build']))
    assert wrappers, 'No supported shell available'
    baseline = inventory()
    assert baseline['active'], 'Import and verify the real bundle before this check'
    config = json.loads(
        subprocess.run(
            ['docker', 'compose', 'config', '--format', 'json'],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    api_port = config['services']['api']['ports'][0]['published']
    scratch = ROOT / '.f0'
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch, prefix='b2-startup-') as directory:
        base = Path(directory)
        invalid = base / 'invalid'
        invalid.mkdir()
        (invalid / 'manifest.json').write_text(
            '{"contract_version":"invalid/v2"}', encoding='utf-8'
        )
        for name, command in wrappers:
            for mode, input_root, expected in (
                ('missing', base / 'absent', 'NO_INPUT'),
                ('invalid', invalid, 'REJECTED'),
                ('unchanged', ROOT / 'market_import_drop', 'NOOP'),
            ):
                environment = os.environ.copy()
                environment['MARKET_IMPORT_DROP_DIR'] = str(input_root)
                result = subprocess.run(
                    command,
                    cwd=ROOT,
                    env=environment,
                    capture_output=True,
                    text=True,
                    timeout=360,
                )
                assert (
                    result.returncode == 0
                ), f'{name} {mode}: wrapper exit {result.returncode}'
                outcomes = []
                for line in result.stdout.splitlines():
                    try:
                        value = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(value, dict) and 'outcome' in value:
                        outcomes.append(value)
                assert (
                    outcomes and outcomes[-1]['outcome'] == expected
                ), f'{name} {mode}: missing {expected}'
                if mode == 'invalid':
                    assert (
                        'core services remain running' in result.stdout + result.stderr
                    )
                    assert outcomes[-1]['exit_code'] == 2
                if mode == 'unchanged':
                    assert all(
                        row['outcome'] == 'NOOP' or row.get('expected_block')
                        for row in outcomes[-1]['datasets']
                    )
                with urllib.request.urlopen(
                    f'http://127.0.0.1:{api_port}/api/ready/', timeout=15
                ) as response:
                    assert response.status == 200
                assert inventory() == baseline, f'{name} {mode}: market state changed'
                print(
                    f'PASS {name} startup {mode}: {expected}; API ready; data/publication/auth unchanged',
                    flush=True,
                )
    print(
        json.dumps(
            {
                'status': 'PASS',
                'wrappers': [name for name, _ in wrappers],
                'baseline': baseline,
            },
            sort_keys=True,
        )
    )


if __name__ == '__main__':
    main()
