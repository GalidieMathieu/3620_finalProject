from collections import defaultdict
import mimetypes

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone

from ..models import (
    DataArtifact,
    DataSource,
    DatasetPublication,
    DatasetRelease,
    Geography,
    MarketDataset,
    MarketMetric,
    MarketObservation,
    MarketSeries,
    ReleaseArtifact,
)
from .errors import ImportRejected
from .policies import PRODUCT_PREFIX, SOURCES
from .readers import read_rows
from .validation import timestamps


def catalog_lock():
    # Short catalog writes and staging share one lock to make cross-dataset
    # source/metric/geography get-or-create races deterministic. Dataset locks
    # separately serialize publication. No additional service is required.
    with connection.cursor() as cursor:
        cursor.execute('SELECT pg_advisory_xact_lock(%s)', [3620001])


def dataset_identity(code, policy, *, product_candidate=False):
    with transaction.atomic():
        catalog_lock()
        name, homepage, _ = SOURCES[policy.source]
        DataSource.objects.bulk_create(
            [
                DataSource(
                    code=policy.source,
                    name=name,
                    homepage_url=homepage,
                    access_method='published_file',
                )
            ],
            ignore_conflicts=True,
        )
        source = DataSource.objects.get(code=policy.source)
        stored_code = f'{PRODUCT_PREFIX}{code}' if product_candidate else code
        identity = {'provider_dataset_code': code} if product_candidate else {}
        MarketDataset.objects.bulk_create(
            [
                MarketDataset(
                    source=source,
                    code=stored_code,
                    name=code,
                    configuration={
                        **identity,
                        'scope_id': policy.scope,
                        'contract_version': 'northstar-prepared-data/v1',
                        'precision_policy': 'exact_numeric_34_18/v1',
                    },
                )
            ],
            ignore_conflicts=True,
        )
        dataset = MarketDataset.objects.get(source=source, code=stored_code)
        if dataset.configuration.get('scope_id') != policy.scope or (
            product_candidate and dataset.configuration.get('provider_dataset_code') != code
        ):
            raise ImportRejected(
                'STORED_SCOPE', 'Stored dataset scope conflicts with this product'
            )
        return dataset


def identities(dataset, policy, prepared):
    metrics = {}
    for code in sorted({identity[0] for identity in prepared.series.values()}):
        unit = policy.metrics[code]
        measurement = (
            'count'
            if unit == 'units'
            else (
                'index'
                if unit.startswith('index_')
                else 'rate' if unit == 'percent_not_fraction' else 'level'
            )
        )
        MarketMetric.objects.bulk_create(
            [
                MarketMetric(
                    code=code,
                    name=code,
                    definition=f'Prepared source measure {code}; source-native unit {unit}',
                    unit=unit,
                    measurement_type=measurement,
                    metadata={
                        'definition_catalog': 'northstar-market-import/v1',
                        'source_code': policy.source,
                    },
                )
            ],
            ignore_conflicts=True,
        )
        metric = MarketMetric.objects.get(code=code)
        documented_native_metric = (
            dataset.configuration.get('provider_dataset_code')
            and metric.measurement_type == 'source_defined'
            and DataArtifact.objects.filter(
                sha256=metric.metadata.get('native_definition_artifact'), kind='prepared',
            ).exists()
        )
        if metric.unit != unit or (
            metric.measurement_type != measurement and not documented_native_metric
        ):
            raise ImportRejected(
                'STORED_METRIC', 'Stored metric definition conflicts with this release'
            )
        metrics[code] = metric
    geographies = {}
    for key, record in prepared.geographies.items():
        namespace, external, boundary = key
        Geography.objects.bulk_create(
            [
                Geography(
                    namespace=namespace,
                    external_code=external,
                    boundary_version=boundary,
                    name=record['name'],
                    level=record['level'],
                    state_code=None if record['level'] in ('nation', 'metro') else 'UT',
                    metadata=record,
                )
            ],
            ignore_conflicts=True,
        )
        geo = Geography.objects.get(
            namespace=namespace, external_code=external, boundary_version=boundary
        )
        if geo.level != record['level'] or geo.name != record['name']:
            raise ImportRejected(
                'STORED_GEOGRAPHY',
                'Stored source geography identity conflicts with this release',
            )
        # Immutable per-release artifacts/observation metadata retain revised QA;
        # do not overwrite old global geographic review metadata here.
        geographies[key] = geo
    series = {}
    for key, identity in prepared.series.items():
        metric_code, geo_key, frequency, segment, adjustment, methodology = identity
        defaults = dict(
            dataset=dataset,
            source_series_key=key,
            metric=metrics[metric_code],
            geography=geographies[geo_key],
            frequency=frequency,
            segment_code=segment,
            seasonal_adjustment=adjustment,
            methodology_code=methodology,
        )
        MarketSeries.objects.bulk_create(
            [MarketSeries(**defaults)], ignore_conflicts=True
        )
        item = MarketSeries.objects.get(dataset=dataset, source_series_key=key)
        if (
            item.metric_id,
            item.geography_id,
            item.frequency,
            item.segment_code,
            item.seasonal_adjustment,
            item.methodology_code,
        ) != (
            metrics[metric_code].pk,
            geographies[geo_key].pk,
            frequency,
            segment,
            adjustment,
            methodology,
        ):
            raise ImportRejected(
                'STORED_SERIES',
                'Existing source series cannot be retargeted to a different definition',
            )
        series[key] = item
    return series


def register_artifact(store, verified, descriptor):
    times = timestamps({'retrieved_at': descriptor.get('retrieved_at')})
    DataArtifact.objects.bulk_create(
        [
            DataArtifact(
                sha256=verified.digest,
                storage_path=verified.path.relative_to(store.root).as_posix(),
                kind=verified.kind,
                content_type=mimetypes.guess_type(verified.relative)[0]
                or 'application/octet-stream',
                size_bytes=verified.size,
                original_filename=verified.relative.split('/')[-1][:255],
                source_url=descriptor.get('source_url'),
                retrieved_at=times['retrieved_at'],
                metadata={'original_publisher': descriptor.get('original_publisher')},
            )
        ],
        ignore_conflicts=True,
    )
    artifact = DataArtifact.objects.get(sha256=verified.digest)
    if artifact.size_bytes != verified.size or (
        verified.kind in ('prepared', 'manifest') and artifact.kind != verified.kind
    ):
        raise ImportRejected(
            'STORED_ARTIFACT',
            'Immutable artifact identity/kind conflicts with this release',
        )
    return artifact


def stage(
    dataset,
    policy,
    entry,
    prepared,
    fingerprint,
    manifest_file,
    store,
    run,
    allow_coverage_loss=False,
):
    with transaction.atomic():
        catalog_lock()
        MarketDataset.objects.select_for_update().get(pk=dataset.pk)
        active = DatasetPublication.objects.filter(dataset=dataset).first()
        old_values = {}
        if active:
            old_values = {
                (key, day): value
                for key, day, value in MarketObservation.objects.filter(
                    release_id=active.active_release_id
                )
                .values_list('series__source_series_key', 'reference_date', 'value')
                .iterator(chunk_size=2000)
            }
        removed = set(old_values) - prepared.keys
        if removed and not allow_coverage_loss:
            raise ImportRejected(
                'COVERAGE_REGRESSION',
                'Candidate removes published series/date coverage; explicit reviewed --allow-coverage-loss is required',
            )
        series = identities(dataset, policy, prepared)
        release = DatasetRelease.objects.create(
            dataset=dataset,
            release_fingerprint=fingerprint,
            contract_version='northstar-prepared-data/v1',
            preparation_version=entry['preparation_version'],
            source_published_at=prepared.times['source_published_at'],
        )
        links = [(manifest_file, 'manifest', {}), *prepared.artifacts]
        positions, linked = defaultdict(int), set()
        for verified, role, descriptor in links:
            if (verified.digest, role) in linked:
                continue
            artifact = register_artifact(store, verified, descriptor)
            ReleaseArtifact.objects.bulk_create(
                [
                    ReleaseArtifact(
                        release=release,
                        artifact=artifact,
                        role=role,
                        position=positions[role],
                    )
                ]
            )
            linked.add((verified.digest, role))
            positions[role] += 1
        batch, added, changed, count = [], 0, 0, 0
        for row in read_rows(prepared.file.path, policy):
            key = row.fields['series_key'], row.reference_date
            if key not in old_values:
                added += 1
            elif old_values[key] != row.value:
                changed += 1
            batch.append(
                MarketObservation(
                    release=release,
                    series=series[row.fields['series_key']],
                    reference_date=row.reference_date,
                    period_start=row.period_start,
                    period_end=row.period_end,
                    value=row.value,
                    source_row_number=row.line,
                    observation_metadata=row.metadata,
                )
            )
            count += 1
            if len(batch) >= 1000:
                MarketObservation.objects.bulk_create(batch, batch_size=1000)
                batch.clear()
        if batch:
            MarketObservation.objects.bulk_create(batch, batch_size=1000)
        if count != prepared.count or release.observations.count() != prepared.count:
            raise ImportRejected(
                'STAGE_COUNT',
                'Staged database count differs from the validated snapshot',
            )
        release.validation_state = 'validated'
        release.validated_at = timezone.now()
        release.validation_summary = {
            'observations': count,
            'series': len(series),
            'geographies': len(prepared.geographies),
            'first_date': prepared.first_date.isoformat(),
            'last_date': prepared.last_date.isoformat(),
            'revision': {'added': added, 'changed': changed, 'removed': len(removed)},
            'precision_policy': 'exact_numeric_34_18/v1',
            'manifest_sha256': manifest_file.digest,
            'scope_id': entry['scope_id'],
            'coverage_loss_reviewed': allow_coverage_loss,
            'provenance_artifacts': len(linked),
            'descriptor_sha256': fingerprint,
        }
        release.save(
            update_fields=['validation_state', 'validated_at', 'validation_summary']
        )
        run.release = release
        run.rows_examined = run.observations_valid = count
        run.observations_missing = prepared.quality.get('reconciliation', {}).get(
            'missing_observations', 0
        )
        run.status = 'validated'
        run.summary = {
            'outcome': 'STAGED',
            'revision': release.validation_summary['revision'],
        }
        run.save()
        return release
