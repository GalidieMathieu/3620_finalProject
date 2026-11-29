from contextlib import contextmanager
import hashlib
import logging

from django.db import connection
from django.utils import timezone

from ..models import (
    DatasetPublication,
    DatasetRelease,
    ImportRun,
    MarketDataset,
    PublicationEvent,
    ValidationIssue,
)
from ..services.publication import publish_release
from .artifacts import ArtifactStore
from .errors import ImportRejected
from .manifest import fingerprint, load_manifest
from .policies import POLICIES, RESEARCH
from .staging import dataset_identity, stage
from .validation import preparation_version, validate_dataset

logger = logging.getLogger(__name__)


@contextmanager
def dataset_lock(source, code):
    key = int.from_bytes(
        hashlib.sha256(f'{source}:{code}'.encode()).digest()[:8], 'big', signed=True
    )
    with connection.cursor() as cursor:
        cursor.execute('SELECT pg_advisory_lock(%s)', [key])
    try:
        yield
    finally:
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_unlock(%s)', [key])


def import_one(entry, store, manifest_bytes, publish, trigger, allow_coverage_loss, *, product_candidate=False):
    code = entry['dataset_code']
    policy = POLICIES.get(code)
    if policy is None:
        return {
            'dataset_code': 'unapproved',
            'outcome': 'REJECTED',
            'code': 'DATASET_NOT_APPROVED',
            'expected_block': False,
        }
    if product_candidate and policy.scope == RESEARCH:
        return {'dataset_code': code, 'outcome': 'REJECTED', 'code': 'RESEARCH_SCOPE', 'expected_block': False}
    dataset = dataset_identity(code, policy, product_candidate=product_candidate)
    try:
        audit_version = preparation_version(entry.get('preparation_version'))
    except ImportRejected:
        # The audit must survive an invalid candidate descriptor. The candidate
        # still fails validation; it is never staged with this placeholder.
        audit_version = 'not_validated'
    run = ImportRun.objects.create(
        dataset=dataset,
        trigger=trigger,
        contract_version='northstar-prepared-data/v1',
        preparation_version=audit_version,
    )
    expected_block = entry['status'] in ('blocked', 'pending')
    try:
        if expected_block or policy.blocked:
            raise ImportRejected(
                'MANIFEST_BLOCKED' if expected_block else 'POLICY_BLOCKED',
                'This dataset is not eligible; no release or observations were staged',
            )
        with dataset_lock(policy.source, code):
            prepared = validate_dataset(entry, policy, store)
            identity = fingerprint(entry)
            existing = DatasetRelease.objects.filter(
                dataset=dataset, release_fingerprint=identity
            ).first()
            if existing:
                if existing.validation_state != 'validated':
                    raise ImportRejected(
                        'EXISTING_CANDIDATE',
                        'An existing release fingerprint is not validated',
                    )
                run.release = existing
                run.rows_examined = run.observations_valid = prepared.count
                run.observations_missing = prepared.quality['reconciliation'].get(
                    'missing_observations', 0
                )
                run.save()
                ever_published = PublicationEvent.objects.filter(
                    new_release=existing
                ).exists()
                if publish and not ever_published:
                    publish_release(
                        existing, run, allow_coverage_loss=allow_coverage_loss
                    )
                    outcome = 'PUBLISHED'
                else:
                    outcome = 'NOOP'
            else:
                manifest_file = store.bytes(manifest_bytes, 'manifest.json', 'manifest')
                release = stage(
                    dataset,
                    policy,
                    entry,
                    prepared,
                    identity,
                    manifest_file,
                    store,
                    run,
                    allow_coverage_loss,
                )
                if publish:
                    publish_release(
                        release, run, allow_coverage_loss=allow_coverage_loss
                    )
                    outcome = 'PUBLISHED'
                else:
                    outcome = 'STAGED'
            run.status = {
                'PUBLISHED': 'published',
                'NOOP': 'noop',
                'STAGED': 'validated',
            }[outcome]
            run.finished_at = timezone.now()
            run.summary = {
                **run.summary,
                'outcome': outcome,
                'candidate_fingerprint': identity,
            }
            run.save()
            MarketDataset.objects.filter(pk=dataset.pk).update(
                last_checked_at=run.finished_at
            )
            return {
                'dataset_code': code,
                'outcome': outcome,
                'observations': prepared.count,
                'release_id': run.release_id,
                'import_run_id': run.pk,
            }
    except ImportRejected as error:
        outcome, status = 'REJECTED', 'rejected'
        issue_code, message, row = error.code, error.message, error.row
    except Exception as error:
        # Never persist provider exception text or SQL parameters, which can
        # contain credentials. Expected validation errors have stable codes.
        logger.error('Market import %s failed (%s)', code, type(error).__name__)
        outcome, status, issue_code, message, row = (
            'FAILED',
            'failed',
            'IMPORT_FAILED',
            'Import failed; active publication was preserved',
            None,
        )
    # Staging can have rolled back its run update; use the durable audit row.
    run.refresh_from_db()
    run.status, run.error_message, run.finished_at = status, message, timezone.now()
    run.observations_rejected = 1 if not expected_block else 0
    run.rows_examined = max(run.rows_examined, (row - 1) if row else 0)
    run.summary = {
        'outcome': outcome,
        'code': issue_code,
        'expected_block': expected_block,
    }
    run.save()
    ValidationIssue.objects.create(
        run=run,
        severity='info' if expected_block else 'error',
        code=issue_code,
        message=message,
        source_location=f'prepared CSV row {row}' if row else None,
    )
    MarketDataset.objects.filter(pk=dataset.pk).update(last_checked_at=run.finished_at)
    return {
        'dataset_code': code,
        'outcome': outcome,
        'code': issue_code,
        'import_run_id': run.pk,
        'expected_block': expected_block,
    }


def synchronize(
    root, publish=False, trigger='manual', allow_coverage_loss=False, dataset_code=None, *, product_candidate=False
):
    if product_candidate and (not dataset_code or publish):
        return {'outcome': 'REJECTED', 'code': 'PRODUCT_STAGING_ONLY', 'datasets': [], 'exit_code': 2}
    try:
        loaded = load_manifest(root)
    except ImportRejected as error:
        return {
            'outcome': 'REJECTED',
            'code': error.code,
            'message': error.message,
            'datasets': [],
            'exit_code': 2,
        }
    except OSError:
        return {
            'outcome': 'FAILED',
            'code': 'INPUT_OR_CONTRACT_ACCESS',
            'datasets': [],
            'exit_code': 1,
        }
    if loaded is None:
        return {'outcome': 'NO_INPUT', 'datasets': [], 'exit_code': 0}
    manifest, data = loaded
    try:
        store = ArtifactStore(root)
    except OSError:
        return {
            'outcome': 'FAILED',
            'code': 'ARTIFACT_STORE_UNAVAILABLE',
            'datasets': [],
            'exit_code': 1,
        }
    results = []
    for entry in manifest['datasets']:
        if dataset_code is not None and entry['dataset_code'] != dataset_code:
            continue
        try:
            result = import_one(
                entry, store, data, publish, trigger, allow_coverage_loss, product_candidate=product_candidate
            )
        except Exception as error:
            logger.error(
                'Market dataset could not be audited (%s)', type(error).__name__
            )
            result = {
                'dataset_code': (
                    entry['dataset_code']
                    if entry['dataset_code'] in POLICIES
                    else 'unapproved'
                ),
                'outcome': 'FAILED',
                'code': 'AUDIT_OR_DATABASE_FAILED',
            }
        results.append(result)
    if dataset_code is not None and not results:
        return {
            'outcome': 'REJECTED',
            'code': 'DATASET_NOT_FOUND',
            'datasets': [],
            'exit_code': 2,
        }
    exit_code = (
        1
        if any(item['outcome'] == 'FAILED' for item in results)
        else (
            2
            if any(
                item['outcome'] == 'REJECTED' and not item.get('expected_block')
                for item in results
            )
            else 0
        )
    )
    outcome = (
        'FAILED'
        if exit_code == 1
        else (
            'REJECTED'
            if exit_code == 2
            else (
                'PUBLISHED'
                if any(item['outcome'] == 'PUBLISHED' for item in results)
                else (
                    'STAGED'
                    if any(item['outcome'] == 'STAGED' for item in results)
                    else 'NOOP'
                )
            )
        )
    )
    return {'outcome': outcome, 'datasets': results, 'exit_code': exit_code}
