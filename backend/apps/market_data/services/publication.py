"""Atomic active-pointer changes; no provider access or HTTP endpoints."""

from django.db import transaction
from django.db.models import Exists, OuterRef
from django.utils import timezone

from ..models import (
    DatasetPublication,
    DatasetRelease,
    MarketDataset,
    MarketObservation,
    PublicationEvent,
)
from ..prepared_import.errors import ImportRejected
from .customer_use import RESEARCH_CONTRACT, customer_permission


def publish_release(release, run=None, reason=None, allow_coverage_loss=False):
    with transaction.atomic():
        dataset = MarketDataset.objects.select_for_update().get(pk=release.dataset_id)
        candidate = DatasetRelease.objects.get(pk=release.pk)
        if (
            candidate.validation_state != "validated"
            or candidate.contract_version == RESEARCH_CONTRACT
            or any(
                metadata.get("publication_approved") is False
                or metadata.get("usage_restriction")
                not in (None, "public", "customer_facing")
                for metadata in (candidate.validation_summary, dataset.configuration)
            )
        ):
            raise ImportRejected(
                "PUBLICATION_STATE",
                "Publication requires a validated candidate with permitted usage",
            )
        previous = DatasetPublication.objects.filter(dataset=dataset).first()
        if previous and previous.active_release_id == candidate.pk:
            return False
        cutoff = timezone.now()
        permission = customer_permission(
            candidate, cutoff, configuration=dataset.configuration
        )
        if dataset.configuration.get("provider_dataset_code") and not permission:
            raise ImportRejected(
                "CUSTOMER_REVIEW_REQUIRED",
                "Product candidates require recorded customer use approval",
            )
        if (
            previous
            and customer_permission(
                previous.active_release,
                cutoff,
                configuration=dataset.configuration,
            )
            and not permission
        ):
            raise ImportRejected(
                "CUSTOMER_REVIEW_REQUIRED",
                "Replacement needs its own customer use approval",
            )
        if previous and not allow_coverage_loss:
            replacement = MarketObservation.objects.filter(
                release=candidate,
                series_id=OuterRef("series_id"),
                reference_date=OuterRef("reference_date"),
            )
            if (
                MarketObservation.objects.filter(release_id=previous.active_release_id)
                .filter(~Exists(replacement))
                .exists()
            ):
                raise ImportRejected(
                    "COVERAGE_REGRESSION",
                    "Publication would remove currently published coverage",
                )
        now = timezone.now()
        DatasetPublication.objects.update_or_create(
            dataset=dataset, defaults={"active_release": candidate, "activated_at": now}
        )
        PublicationEvent.objects.create(
            dataset=dataset,
            previous_release_id=previous.active_release_id if previous else None,
            new_release=candidate,
            run=run,
            activated_at=now,
            reason=reason or ("update" if previous else "initial"),
        )
        # Deferred PostgreSQL triggers check the final pointer/event pair at commit.
        return True
