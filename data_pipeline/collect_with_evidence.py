"""Collect with exact HTTP response bodies. Credentials are never written.
Use --prompt-census for an echo-disabled interactive key; otherwise environment.
"""

from northstar_data.layout import data_dir, resolve_legacy_path
import argparse, datetime, getpass, hashlib, json, os
from pathlib import Path
from northstar_data import cli
from northstar_data.acquire import client, safe_url
from northstar_data.config import SOURCES


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, default=Path('..'))
    ap.add_argument('--prompt-census', action='store_true')
    ap.add_argument('--only', nargs='+')
    ap.add_argument('--refresh', action='store_true')
    a = ap.parse_args()
    root = a.root.resolve()
    if a.prompt_census:
        os.environ['CENSUS_API_KEY'] = getpass.getpass('Census key (input hidden): ')
    folder = data_dir(root, '01_raw_data') / 'http_responses'
    folder.mkdir(parents=True, exist_ok=True)
    ledger = data_dir(root, '03_quality_reports') / 'http_response_provenance.json'
    records = json.loads(ledger.read_text()) if ledger.exists() else []

    def record(r, *args, **kwargs):
        if r.status_code != 200:
            return
        body = r.content
        key = os.getenv('CENSUS_API_KEY', '')
        if key and key.encode() in body:
            raise ValueError(
                'Response unexpectedly contains credential; refusing to save'
            )
        sha = hashlib.sha256(body).hexdigest()
        # Content-addressed names preserve each original response, including paging.
        dest = folder / (sha + '.json')
        try:
            r.json()
        except ValueError:
            return
        dest.write_bytes(body)
        records.append(
            {
                'source_url': safe_url(r.url),
                'retrieved_at_utc': datetime.datetime.now(
                    datetime.timezone.utc
                ).isoformat(),
                'raw_path': str(dest.relative_to(root)),
                'sha256': sha,
                'bytes': len(body),
                'status_code': r.status_code,
                'content_type': r.headers.get('Content-Type'),
                'last_modified': r.headers.get('Last-Modified'),
            }
        )
        ledger.write_text(json.dumps(records, indent=2))

    session = client()
    session.hooks['response'].append(record)
    cli.client = lambda: session
    try:
        cli.run(root, collect=True, only=a.only, refresh=a.refresh)
    finally:
        os.environ.pop('CENSUS_API_KEY', None)


if __name__ == '__main__':
    main()
