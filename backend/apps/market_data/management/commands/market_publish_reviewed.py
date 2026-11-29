"""Operator-reviewed activation of a staged B2 release with audit evidence."""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.utils import timezone

from ...models import DatasetRelease, MarketDataset, MarketSeries, ReleaseUseDecision
from ...prepared_import.errors import ImportRejected
from ...prepared_import.policies import POLICIES, PRODUCT_PREFIX, RESEARCH
from ...services.customer_use import blocks_customer_use, eligible_release
from ...services.publication import publish_release
from ...services.simulation_references import METRICS, covered


def validate_candidate(release):
    dataset = release.dataset
    provider_code = dataset.configuration.get("provider_dataset_code") or dataset.code
    policy = POLICIES.get(provider_code)
    if (
        not eligible_release(release)
        or blocks_customer_use(dataset.configuration)
        or not dataset.active
        or dataset.code not in (provider_code, f"{PRODUCT_PREFIX}{provider_code}")
        or not policy
        or policy.blocked
        or policy.scope == RESEARCH
        or policy.source != dataset.source.code
        or release.validation_summary.get("scope_id") != policy.scope
        or (release.source_published_at or release.first_seen_at) > timezone.now()
    ):
        raise CommandError(
            "Expected an eligible validated B2 release for a supported product dataset."
        )
    links = release.artifact_links
    if (
        not links.filter(role="source_input", artifact__kind="raw_source")
        .exclude(artifact__source_url__isnull=True)
        .exclude(artifact__source_url="")
        .exists()
    ):
        raise CommandError(
            "The release needs a sealed original source artifact with its source URL."
        )
    if not links.filter(
        role="manifest",
        artifact__sha256=release.validation_summary.get("manifest_sha256"),
    ).exists():
        raise CommandError(
            "The release needs the verified manifest identified by its validation record."
        )
    observations = release.observations.filter(series_id=OuterRef("pk"))
    metrics = {metric for metric, _ in METRICS.values()} & policy.metrics.keys()
    series = (
        MarketSeries.objects.filter(
            dataset=dataset,
            metric__code__in=metrics,
            frequency=policy.frequency,
            geography__namespace=policy.namespace,
            geography__level=policy.level,
            is_active=True,
        )
        .filter(Exists(observations))
        .select_related("geography")
    )
    for item in series.iterator(chunk_size=100):
        geo = item.geography
        if policy.level == "nation" and geo.external_code == "US":
            return
        if covered(geo, timezone.localdate())[0]:
            return
    raise CommandError(
        "The release has no supported series with reviewed display geography."
    )


class Command(BaseCommand):
    help = (
        "Review or revoke customer use of one staged release. Preview is the default."
    )

    def add_arguments(self, parser):
        parser.add_argument("action", choices=("approve", "revoke"))
        parser.add_argument("release_id", type=int)
        parser.add_argument("--fingerprint", required=True)
        parser.add_argument("--reviewer", required=True)
        parser.add_argument("--evidence-reference", required=True)
        parser.add_argument("--attribution", default="")
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        release = (
            DatasetRelease.objects.select_related("dataset__source")
            .filter(
                pk=options["release_id"],
                release_fingerprint=options["fingerprint"],
            )
            .first()
        )
        if not release:
            raise CommandError(
                "Release ID and fingerprint must match the same release."
            )
        approve = options["action"] == "approve"
        fields = {
            key: options[key].strip()
            for key in ("reviewer", "evidence_reference", "attribution")
        }
        for key, limit in (
            ("reviewer", 120),
            ("evidence_reference", 500),
            ("attribution", 250),
        ):
            if len(fields[key]) > limit or (
                not fields[key] and (key != "attribution" or approve)
            ):
                raise CommandError(f"A valid {key} is required for this decision.")
        if approve:
            validate_candidate(release)
        if not options["apply"]:
            self.stdout.write(
                f"PREVIEW {options['action']} {release.pk} {release.release_fingerprint}"
            )
            return

        try:
            with transaction.atomic():
                MarketDataset.objects.select_for_update().get(pk=release.dataset_id)
                release.refresh_from_db()
                if approve:
                    validate_candidate(release)
                decision = (
                    ReleaseUseDecision.objects.filter(release=release)
                    .order_by("-id")
                    .first()
                )
                if (
                    decision is None
                    or decision.approved != approve
                    or any(
                        getattr(decision, key) != value for key, value in fields.items()
                    )
                ):
                    decision = ReleaseUseDecision.objects.create(
                        release=release, approved=approve, **fields
                    )
                if approve:
                    publish_release(release)
        except ImportRejected as error:
            raise CommandError(f"{error.code}: {error.message}") from error
        self.stdout.write(f"RECORDED {decision.pk} {options['action']} {release.pk}")
