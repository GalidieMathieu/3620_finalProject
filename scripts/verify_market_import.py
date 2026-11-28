#!/usr/bin/env python3
"""Read-only, complete prepared-to-published comparison; run from backend or Docker /app.

No provider access, preparation, publication or database writes are performed.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys


def verify(root):
    from django.conf import settings
    from apps.market_data.models import (
        DataArtifact,
        DatasetPublication,
        DatasetRelease,
        Geography,
        MarketObservation,
        MarketSeries,
        PublicationEvent,
    )
    from apps.market_data.prepared_import.artifacts import safe_open
    from apps.market_data.prepared_import.manifest import fingerprint, load_manifest
    from apps.market_data.prepared_import.policies import POLICIES
    from apps.market_data.prepared_import.readers import read_rows

    loaded = load_manifest(root)
    assert loaded is not None, 'No v1 manifest'
    manifest, _ = loaded
    checked = set()

    def check_file(relative, expected):
        identity = (relative, expected)
        if identity in checked:
            return
        with safe_open(root, relative, settings.MARKET_MAX_ARTIFACT_BYTES) as stream:
            actual = hashlib.file_digest(stream, 'sha256').hexdigest()
        assert actual == expected, 'Declared file checksum mismatch'
        checked.add(identity)

    result, published = [], 0
    for entry in manifest['datasets']:
        for field, digest_field in (
            ('prepared_file', 'prepared_sha256'),
            ('quality_report', 'quality_sha256'),
            ('geography_mapping_file', 'geography_mapping_sha256'),
        ):
            if field in entry:
                check_file(entry[field], entry[digest_field])
        for artifact in entry.get('input_artifacts', []):
            if 'relative_path' in artifact:
                check_file(artifact['relative_path'], artifact['sha256'])
        code = entry['dataset_code']
        publication = (
            DatasetPublication.objects.filter(
                dataset__code=code,
                dataset__source__code=entry['source_code'],
            )
            .select_related('active_release', 'dataset')
            .first()
        )
        if entry['status'] != 'validated':
            assert publication is None, 'Blocked dataset has an active publication'
            result.append(
                {'dataset_code': code, 'status': 'BLOCKED', 'observations': 0}
            )
            continue
        assert publication is not None, 'Eligible dataset is not published'
        release = publication.active_release
        assert release.validation_state == 'validated'
        assert release.release_fingerprint == fingerprint(
            entry
        ), 'Active snapshot is not this bundle'
        assert publication.dataset.configuration['scope_id'] == entry['scope_id']
        observations = {}
        for row in (
            MarketObservation.objects.filter(release=release)
            .select_related(
                'series__geography',
                'series__metric',
            )
            .iterator(chunk_size=2000)
        ):
            key = (row.series.source_series_key, row.reference_date)
            assert key not in observations, 'Duplicate published observation'
            observations[key] = row
        count = 0
        policy = POLICIES[code]
        for row in read_rows(Path(root) / entry['prepared_file'], policy):
            fields = row.fields
            observation = observations.pop((fields['series_key'], row.reference_date))
            assert (
                observation.value == row.value
            ), 'Published numeric value differs from prepared input'
            assert (
                observation.period_start == row.period_start
                and observation.period_end == row.period_end
            )
            assert (
                observation.observation_metadata == row.metadata
            ), 'Published metadata differs'
            series, geo = observation.series, observation.series.geography
            assert (
                geo.namespace,
                geo.external_code,
                geo.boundary_version,
                geo.name,
                geo.level,
            ) == (
                fields['geography_namespace'],
                fields['geography_code'],
                fields['boundary_version'],
                fields['geography_name'],
                fields['geography_level'],
            )
            assert (
                series.metric.code,
                series.metric.unit,
                series.frequency,
                series.segment_code,
                series.seasonal_adjustment,
                series.methodology_code,
            ) == (
                fields['metric_code'],
                fields['unit'],
                fields['frequency'],
                fields['segment_code'],
                fields['seasonal_adjustment'],
                fields['methodology_code'],
            )
            count += 1
        assert not observations, 'Published rows are absent from the prepared snapshot'
        assert (
            count == entry['expected_observations']
        ), 'Published count differs from the manifest'
        published += count
        result.append(
            {
                'dataset_code': code,
                'status': 'PASS',
                'observations': count,
                'scope_id': entry['scope_id'],
                'release_id': release.pk,
            }
        )

    for artifact in DataArtifact.objects.iterator():
        with safe_open(
            settings.MARKET_ARTIFACT_ROOT,
            artifact.storage_path,
            settings.MARKET_MAX_ARTIFACT_BYTES,
        ) as stream:
            assert os.fstat(stream.fileno()).st_size == artifact.size_bytes
            assert (
                hashlib.file_digest(stream, 'sha256').hexdigest() == artifact.sha256
            ), 'Retained artifact corruption'
    return dict(
        status='PASS',
        datasets=result,
        verified_input_files=len(checked),
        published_observations=published,
        total_observations=MarketObservation.objects.count(),
        releases=DatasetRelease.objects.count(),
        publications=DatasetPublication.objects.count(),
        publication_events=PublicationEvent.objects.count(),
        artifacts=DataArtifact.objects.count(),
        geographies=Geography.objects.count(),
        series=MarketSeries.objects.count(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default='/imports', type=Path)
    arguments = parser.parse_args()
    sys.path.insert(0, str(Path.cwd()))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    import django

    django.setup()
    print(json.dumps(verify(arguments.root), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
