#!/usr/bin/env python3
"""F0 Docker smoke checks; optionally restart this Compose stack to test durability.

Requires an already built/running stack. Uses only the Python standard library.
Never imports market data. The optional persistence probe owns a unique scratch
table and artifact file, removes both, and never deletes volumes.
"""
import argparse
import json
from pathlib import Path
import subprocess
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]


def compose(*args, input=None):
    result = subprocess.run(
        ['docker', 'compose', *args], cwd=ROOT, input=input,
        text=True, capture_output=True, check=False,
    )
    if result.returncode:
        # Do not echo resolved Compose environments, which include credentials.
        raise RuntimeError(f'docker compose {args[0]} failed (exit {result.returncode})')
    return result.stdout


def api_python(code):
    return compose('exec', '-T', 'api', 'python', '-c',
                   "import os; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings'); "
                   'import django; django.setup(); ' + code)


def http_checks(config):
    def port(service):
        return config['services'][service]['ports'][0]['published']

    for service, path, expected in [
        ('api', '/api/health/', {'status': 'ok', 'service': 'northstar-api'}),
        ('api', '/api/ready/', {'status': 'ok', 'database': 'ok'}),
        ('frontend', '/', None),
        ('frontend', '/api/health/', {'status': 'ok', 'service': 'northstar-api'}),
        ('pgadmin', '/misc/ping', None),
        ('pgadmin', '/', None),
    ]:
        url = f'http://127.0.0.1:{port(service)}{path}'
        with urllib.request.urlopen(url, timeout=15) as response:
            body = response.read()
            assert response.status == 200, url
            if expected is not None:
                assert json.loads(body) == expected, url
        print(f'PASS HTTP {url}')


def pgadmin_connection(config):
    env = config['services']['api']['environment']
    credentials = {
        'host': 'db', 'port': 5432, 'dbname': env['POSTGRES_DB'],
        'user': env['POSTGRES_USER'], 'password': env['POSTGRES_PASSWORD'],
        'connect_timeout': 5,
    }
    # Password travels through stdin, never the command line or printed output.
    code = (
        'import json, sys, psycopg; '
        'credentials = json.load(sys.stdin); '
        'conn = psycopg.connect(**credentials); '
        'assert conn.execute("SELECT current_database()").fetchone()[0] == credentials["dbname"]; '
        'conn.close(); '
        'import sqlite3; '
        'registry = sqlite3.connect("file:/var/lib/pgadmin/pgadmin4.db?mode=ro", uri=True); '
        'assert registry.execute("SELECT host FROM server WHERE host = ?", ("db",)).fetchone(); '
        'registry.close()'
    )
    compose('exec', '-T', 'pgadmin', '/venv/bin/python3', '-c', code,
            input=json.dumps(credentials))
    print('PASS pgAdmin registered server and authenticated PostgreSQL connection from pgAdmin container')


def persistence_checks(config):
    token = uuid.uuid4().hex
    table = f'f0_probe_{token}'
    artifact = f'/var/lib/northstar/market/.f0-{token}'
    try:
        api_python(
            'from django.db import connection; from pathlib import Path; '
            f'cursor = connection.cursor(); cursor.execute("CREATE TABLE {table} (value text)"); '
            f'cursor.execute("INSERT INTO {table} VALUES (%s)", ["{token}"]); '
            f'Path("{artifact}").write_text("{token}")'
        )
        print('Created isolated scratch table and artifact; restarting without deleting volumes', flush=True)
        compose('down')
        compose('up', '-d', '--wait', '--wait-timeout', '180', '--pull', 'never')
        api_python(
            'from django.db import connection; from pathlib import Path; '
            f'cursor = connection.cursor(); cursor.execute("SELECT value FROM {table}"); '
            f'assert cursor.fetchone() == ("{token}",); '
            f'assert Path("{artifact}").read_text() == "{token}"'
        )
        print('PASS PostgreSQL row and market_artifacts file survived compose down/up')
        http_checks(config)
        pgadmin_connection(config)
    finally:
        api_python(
            'from django.db import connection; from pathlib import Path; '
            f'connection.cursor().execute("DROP TABLE IF EXISTS {table}"); '
            f'Path("{artifact}").unlink(missing_ok=True)'
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restart-persistence', action='store_true',
                        help='Stop/restart this Compose stack and verify isolated probe persistence')
    args = parser.parse_args()
    config = json.loads(compose('config', '--format', 'json'))
    http_checks(config)
    pgadmin_connection(config)
    if args.restart_persistence:
        persistence_checks(config)


if __name__ == '__main__':
    main()
