"""Bounded reads from eligible Northstar publication snapshots."""

from datetime import datetime, time

from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from ..models import (
    DatasetPublication,
    MarketObservation,
    MarketSeries,
    PublicationEvent,
)
from .analytics import coverage
from .simulation_references import METRICS, NATIONAL, covered

MAX_HISTORY_YEARS = 30
ACS_OBSERVATION_FIELDS = (
    "margin_of_error_90pct",
    "margin_of_error_suppressed_or_unavailable",
)


def day_cutoff(day):
    return timezone.make_aware(datetime.combine(day, time.max))


def eligible_release(release):
    return release.validation_state == "validated" and usage_allowed(
        release.validation_summary
    )


def usage_allowed(metadata):
    approval = metadata.get("publication_approved")
    return (approval is None or approval is True) and metadata.get(
        "usage_restriction"
    ) in (None, "public", "customer_facing")


def series_metadata(series, kind, policy):
    geo, metric, dataset = series.geography, series.metric, series.dataset
    return {
        "series_id": str(series.pk),
        "kind": kind,
        "metric": metric.code,
        "definition": metric.definition,
        "unit": metric.unit,
        "frequency": series.frequency,
        "segment": series.segment_code,
        "seasonal_adjustment": series.seasonal_adjustment,
        "methodology": series.methodology_code,
        "source_series_key": series.source_series_key,
        "dataset": dataset.code,
        "source": dataset.source.code,
        "source_name": dataset.source.name,
        "source_url": dataset.source_url or dataset.source.homepage_url,
        "geography": {
            "id": str(geo.pk),
            "name": geo.name,
            "level": geo.level,
            "namespace": geo.namespace,
            "code": geo.external_code,
            "boundary_version": geo.boundary_version,
        },
        "geography_role": (
            "national_benchmark" if kind in NATIONAL else "selected_geography"
        ),
        "coverage_policy_id": str(policy.pk) if policy else None,
        "coverage_policy_version": policy.version if policy else None,
    }


def release_metadata(release, activated_at):
    return {
        "release_id": str(release.pk),
        "release_fingerprint": release.release_fingerprint,
        "preparation_version": release.preparation_version,
        "contract_version": release.contract_version,
        "source_published_at": release.source_published_at,
        "first_seen_at": release.first_seen_at,
        "activated_at": activated_at,
        "available_at": release.source_published_at or release.first_seen_at,
        "availability_basis": (
            "source_published" if release.source_published_at else "first_seen"
        ),
    }


def public_observation(row):
    metadata = row["observation_metadata"].get("acs")
    row["observation_metadata"] = {}
    if isinstance(metadata, dict):
        row["observation_metadata"]["acs"] = {
            key: metadata[key] for key in ACS_OBSERVATION_FIELDS if key in metadata
        }
    return row


class MarketDataQueryService:
    @staticmethod
    def series(kind):
        code, unit = METRICS[kind]
        queryset = MarketSeries.objects.filter(
            metric__code=code,
            metric__unit=unit,
            is_active=True,
            dataset__active=True,
        ).select_related("metric", "geography", "dataset__source")
        if kind in NATIONAL:
            return queryset.filter(
                geography__level="nation",
                geography__external_code="US",
                geography__namespace__in=("nation", "fred_nation"),
            )
        return queryset.filter(geography__level__in=("county", "city", "zip"))

    @staticmethod
    def snapshot(dataset_id, cutoff, *, historical):
        if historical:
            record = (
                PublicationEvent.objects.filter(
                    dataset_id=dataset_id, activated_at__lte=cutoff
                )
                .select_related("new_release")
                .order_by("-activated_at", "-id")
                .first()
            )
            release = record.new_release if record else None
        else:
            record = (
                DatasetPublication.objects.filter(
                    dataset_id=dataset_id, activated_at__lte=cutoff
                )
                .select_related("active_release")
                .first()
            )
            release = record.active_release if record else None
        if (
            release
            and eligible_release(release)
            and (release.source_published_at or release.first_seen_at) <= cutoff
        ):
            return release, record.activated_at
        return None

    def get_available_series(self, kind, as_of, *, geography_id=None, after=0):
        cutoff = min(day_cutoff(as_of), timezone.now())
        publications = PublicationEvent.objects.filter(activated_at__lte=cutoff)
        if not publications.exists():
            return {"series": [], "next_after": None}
        candidates_with_history = Exists(
            publications.filter(dataset_id=OuterRef("dataset_id"))
        )
        queryset = (
            self.series(kind).filter(pk__gt=after).filter(candidates_with_history)
        )
        if geography_id is not None and kind not in NATIONAL:
            queryset = queryset.filter(geography_id=geography_id)
        # Cursor tracks examined rows, including those rejected by coverage policy.
        candidates = list(queryset.order_by("pk")[:101])
        output = []
        snapshots = {}
        for series in candidates[:100]:
            if not usage_allowed(series.dataset.configuration):
                continue
            if series.dataset_id not in snapshots:
                snapshots[series.dataset_id] = self.snapshot(
                    series.dataset_id, cutoff, historical=True
                )
            snapshot = snapshots[series.dataset_id]
            allowed, policy = (
                (True, None) if kind in NATIONAL else covered(series.geography, as_of)
            )
            if (
                snapshot
                and allowed
                and self.observations(series.pk, snapshot[0].pk, as_of).exists()
            ):
                output.append(
                    {
                        **series_metadata(series, kind, policy),
                        **release_metadata(*snapshot),
                    }
                )
        return {
            "series": output,
            "next_after": str(candidates[99].pk) if len(candidates) > 100 else None,
        }

    @staticmethod
    def observations(series_id, release_id, end_date):
        return MarketObservation.objects.filter(
            series_id=series_id,
            release_id=release_id,
            reference_date__lte=end_date,
            validation_status__in=("valid", "warning_accepted"),
        ).filter(Q(period_end__isnull=True) | Q(period_end__lte=end_date))

    def selection(self, kind, series_id, geography_id, published_at):
        cutoff = min(published_at or timezone.now(), timezone.now())
        series = self.series(kind).filter(pk=series_id).first()
        if not series or (kind not in NATIONAL and geography_id != series.geography_id):
            return {
                "status": "unavailable",
                "reason": "series_or_geography_unavailable",
            }
        if not usage_allowed(series.dataset.configuration):
            return {"status": "unavailable", "reason": "no_eligible_publication"}
        allowed, policy = (
            (True, None)
            if kind in NATIONAL
            else covered(series.geography, timezone.localtime(cutoff).date())
        )
        snapshot = self.snapshot(
            series.dataset_id, cutoff, historical=published_at is not None
        )
        if not allowed or not snapshot:
            return {"status": "unavailable", "reason": "no_eligible_publication"}
        release, activated_at = snapshot
        return {
            "status": "available",
            "data_kind": "observed",
            **series_metadata(series, kind, policy),
            **release_metadata(release, activated_at),
        }

    def selected_rows(self, selection, end_date, published_at):
        cutoff_date = timezone.localtime(
            min(published_at or timezone.now(), timezone.now())
        ).date()
        return self.observations(
            selection["series_id"], selection["release_id"], min(end_date, cutoff_date)
        ).values(
            "reference_date",
            "value",
            "period_start",
            "period_end",
            "validation_status",
            "observation_metadata",
        )

    def get_latest_observation(
        self,
        kind,
        series_id,
        as_of_reference_date=None,
        *,
        geography_id=None,
        published_at=None
    ):
        selection = self.selection(kind, series_id, geography_id, published_at)
        if selection["status"] != "available":
            return selection
        row = (
            self.selected_rows(
                selection, as_of_reference_date or timezone.localdate(), published_at
            )
            .order_by("-reference_date")
            .first()
        )
        return (
            {**selection, **public_observation(row)}
            if row
            else {"status": "unavailable", "reason": "no_observations_in_period"}
        )

    def get_release_metadata(
        self, kind, series_id, *, geography_id=None, published_at=None
    ):
        return self.selection(kind, series_id, geography_id, published_at)

    def get_history(
        self,
        kind,
        series_id,
        start_date,
        end_date,
        *,
        geography_id=None,
        published_at=None
    ):
        if (
            end_date < start_date
            or (end_date - start_date).days > MAX_HISTORY_YEARS * 366
        ):
            raise ValueError("Use a nonempty interval of at most 30 years.")
        selection = self.selection(kind, series_id, geography_id, published_at)
        if selection["status"] != "available":
            return selection
        rows = list(
            self.selected_rows(selection, end_date, published_at)
            .filter(reference_date__gte=start_date)
            .order_by("reference_date")[:11001]
        )
        if len(rows) > 11000:
            return {"status": "unavailable", "reason": "observation_limit_exceeded"}
        return {
            **selection,
            "status": "available" if rows else "unavailable",
            "reason": None if rows else "no_observations_in_period",
            "start_date": start_date,
            "end_date": end_date,
            "observations": [public_observation(row) for row in rows],
            "coverage": coverage(selection["frequency"], start_date, end_date, rows),
        }

    def get_history_as_published(
        self, kind, series_id, published_at, start_date, end_date, **kwargs
    ):
        return self.get_history(
            kind, series_id, start_date, end_date, published_at=published_at, **kwargs
        )
