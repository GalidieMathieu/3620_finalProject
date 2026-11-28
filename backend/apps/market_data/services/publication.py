"""Atomic active-pointer changes; no provider access or HTTP endpoints."""

from django.db import transaction
from django.utils import timezone

from ..models import (
    DatasetPublication,
    DatasetRelease,
    MarketDataset,
    MarketObservation,
    PublicationEvent,
)
from ..prepared_import.errors import ImportRejected


def publish_release(release, run=None, reason=None, allow_coverage_loss=False):
    with transaction.atomic():
        dataset = MarketDataset.objects.select_for_update().get(pk=release.dataset_id)
        candidate = DatasetRelease.objects.get(pk=release.pk)
        if candidate.validation_state != 'validated':
            raise ImportRejected(
                'PUBLICATION_STATE', 'Only a validated candidate may become active'
            )
        previous = DatasetPublication.objects.filter(dataset=dataset).first()
        if previous and previous.active_release_id == candidate.pk:
            return False
        if previous and not allow_coverage_loss:
            old_keys = set(
                MarketObservation.objects.filter(
                    release_id=previous.active_release_id
                ).values_list('series_id', 'reference_date')
            )
            new_keys = set(
                MarketObservation.objects.filter(release=candidate).values_list(
                    'series_id', 'reference_date'
                )
            )
            if old_keys - new_keys:
                raise ImportRejected(
                    'COVERAGE_REGRESSION',
                    'Publication would remove currently published coverage',
                )
        now = timezone.now()
        DatasetPublication.objects.update_or_create(
            dataset=dataset, defaults={'active_release': candidate, 'activated_at': now}
        )
        PublicationEvent.objects.create(
            dataset=dataset,
            previous_release_id=previous.active_release_id if previous else None,
            new_release=candidate,
            run=run,
            activated_at=now,
            reason=reason or ('update' if previous else 'initial'),
        )
        # Deferred PostgreSQL triggers check the final pointer/event pair at commit.
        return True
