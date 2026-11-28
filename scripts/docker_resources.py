"""Optional, read-only resource snapshot; no services, deletion or dependencies.

Use --preflight before startup/import and --inventory for the slower disk audit.
Every external command has a timeout. Output excludes container environments.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def run(*command):
    try:
        result = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=25)
        return {'exit_code': result.returncode,
                'stdout': result.stdout.decode('utf8', errors='replace').strip(),
                'stderr': result.stderr.decode('utf8', errors='replace').strip()}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {'error': str(exc)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', action='store_true')
    parser.add_argument('--preflight', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = {'captured_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'host_disk': dict(zip(('total', 'used', 'free'), shutil.disk_usage(ROOT))),
              'logical_cpus': os.cpu_count()}
    if sys.platform == 'win32':
        report['windows_memory'] = run('powershell', '-NoProfile', '-Command',
            'Get-CimInstance Win32_OperatingSystem | Select-Object TotalVisibleMemorySize,FreePhysicalMemory | ConvertTo-Json')
    report['engine'] = run('docker', 'info', '--format', '{{json .ServerVersion}}')
    report['containers'] = run('docker', 'ps', '-a', '--format', '{{json .}}')
    report['stats'] = run('docker', 'stats', '--no-stream', '--format', '{{json .}}')
    report['northstar_state'] = run('docker', 'compose', 'ps', '-a', '--format', 'json')
    report['database'] = run('docker', 'compose', 'exec', '-T', 'db', 'sh', '-c',
        'set -e; psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c '
        '"SELECT name,setting,unit FROM pg_settings WHERE name IN '
        "('shared_buffers','work_mem','maintenance_work_mem','autovacuum_work_mem',"
        "'hash_mem_multiplier','max_connections','temp_file_limit','max_wal_size'); "
        'SELECT datname,pg_database_size(oid) AS bytes FROM pg_database;"; '
        'df -Pk "$PGDATA"; du -sk "$PGDATA" "$PGDATA/pg_wal"')
    # Selected inspect fields only; never print Env, credentials or application logs.
    ids = run('docker', 'ps', '-aq')
    if ids.get('exit_code') == 0 and ids['stdout']:
        report['limits_mounts_oom'] = run('docker', 'inspect', '--format',
            '{"name":{{json .Name}},"labels":{{json .Config.Labels}},'
            '"memory":{{.HostConfig.Memory}},"memory_swap":{{.HostConfig.MemorySwap}},'
            '"nano_cpus":{{.HostConfig.NanoCpus}},"restart_count":{{.RestartCount}},'
            '"oom_killed":{{.State.OOMKilled}},"mounts":{{json .Mounts}}}',
            *ids['stdout'].split())
    if args.inventory:
        report['storage'] = run('docker', 'system', 'df', '-v')
        report['volumes'] = run('docker', 'volume', 'ls', '--format', '{{json .}}')
        report['images'] = run('docker', 'image', 'ls', '--digests', '--format', '{{json .}}')
    errors = []
    if args.preflight:
        minimum = int(os.environ.get('NORTHSTAR_MIN_FREE_GIB', '40'))
        if minimum < 0:
            errors.append('NORTHSTAR_MIN_FREE_GIB must be nonnegative')
        if report['host_disk']['free'] < minimum * 1024**3:
            errors.append(f'Host drive has {report["host_disk"]["free"]/1024**3:.2f} GiB free; {minimum} GiB required. No import started.')
        engine = report['engine']
        if engine.get('exit_code') != 0 or not engine.get('stdout', '').strip('"') or engine.get('stderr'):
            errors.append('Docker engine unavailable; inventory and database capacity cannot be verified.')
        running = run('docker', 'ps', '--format', '{{.Label "com.docker.compose.project"}}')
        if running.get('exit_code') != 0:
            errors.append('Cannot verify that the isolated test workload is stopped.')
        elif any(line in ('northstar-foundation-test', 'northstar-smoke') for line in running['stdout'].splitlines()):
            errors.append('Isolated Northstar database workload is running. Do not run two database/import stacks.')
        report['preflight'] = {'status': 'FAIL' if errors else 'PASS', 'errors': errors,
                               'limitation': 'Minimum headroom is not a prediction of final import size. Check Docker-volume free space and monitor the Windows backing drive during import.'}
    encoded = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded + '\n', encoding='utf8')
    print(encoded)
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
