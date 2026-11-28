"""Synthetic database fixtures only, never loaded into the application database."""
from hashlib import sha256

from django.db import connection, transaction
from django.utils import timezone

from apps.market_data.models import (
    DataArtifact, DataSource, DatasetPublication, DatasetRelease, Geography,
    MarketDataset, MarketMetric, MarketObservation, MarketSeries, PublicationEvent,
    ReleaseArtifact,
)


def digest(value):
    return sha256(value.encode()).hexdigest()


def make_release(dataset, label):
    return DatasetRelease.objects.create(
        dataset=dataset, release_fingerprint=digest(label),
        contract_version='northstar-prepared-data/v1', preparation_version=label,
    )


def add_artifact(release, role, kind, position=0):
    fingerprint = digest(f'{release.pk}-{role}-{position}')
    artifact = DataArtifact.objects.create(
        sha256=fingerprint, storage_path=f'sha256/{fingerprint}', kind=kind,
        content_type='application/octet-stream', size_bytes=123,
        original_filename=f'test-only-{role}-{position}',
    )
    return ReleaseArtifact.objects.create(release=release, artifact=artifact, role=role, position=position)


def validate_release(release):
    add_artifact(release, 'manifest', 'manifest')
    add_artifact(release, 'prepared_observations', 'prepared')
    release.validation_state = 'validated'
    release.validated_at = timezone.now()
    release.save()
    return release


def assert_deferred_constraints():
    with connection.cursor() as cursor:
        cursor.execute('SET CONSTRAINTS ALL IMMEDIATE')
        cursor.execute('SET CONSTRAINTS ALL DEFERRED')


def publish_for_test(release, reason=None, run=None, event_first=False):
    # Demonstrates the future caller's locking/transaction contract, not an app
    # publication service or importer. All data stay in Django's test database.
    with transaction.atomic():
        MarketDataset.objects.select_for_update().get(pk=release.dataset_id)
        old = DatasetPublication.objects.filter(dataset_id=release.dataset_id).first()
        activated = timezone.now()
        event = PublicationEvent(
            dataset_id=release.dataset_id, new_release=release,
            previous_release_id=old.active_release_id if old else None,
            activated_at=activated, reason=reason or ('update' if old else 'initial'), run=run,
        )
        if event_first:
            event.save()
        DatasetPublication.objects.update_or_create(
            dataset_id=release.dataset_id,
            defaults={'active_release': release, 'activated_at': activated},
        )
        if not event_first:
            event.save()
        assert_deferred_constraints()
        return event


def make_fixture():
    source = DataSource.objects.create(code='test_source', name='Synthetic test source',
                                       homepage_url='https://example.com', access_method='local')
    dataset = MarketDataset.objects.create(source=source, code='test_housing', name='Synthetic test dataset')
    geography = Geography.objects.create(namespace='test_city', external_code='00001',
                                         boundary_version='test-v1', name='Test city', level='city',
                                         metadata={'display_approved': True, 'address_eligible': False})
    metric = MarketMetric.objects.create(code='test_home_value', name='Test value',
                                         definition='Synthetic test measure', unit='USD', measurement_type='level')
    series = MarketSeries.objects.create(dataset=dataset, metric=metric, geography=geography,
                                         source_series_key='test-series', frequency='monthly',
                                         segment_code='not_applicable', seasonal_adjustment='not_applicable',
                                         methodology_code='test-v1')
    release = make_release(dataset, 'test-release-v1')
    return source, dataset, geography, metric, series, release


def make_observation(release, series, **overrides):
    values = dict(release=release, series=series, reference_date='2025-01-01', value='123.12345678')
    values.update(overrides)
    return MarketObservation.objects.create(**values)
