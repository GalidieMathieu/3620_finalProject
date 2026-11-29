"""Customer use policy shared by publication and public market reads."""

from ..models import ReleaseUseDecision
from ..prepared_import.policies import RESEARCH

PREPARED_CONTRACT = "northstar-prepared-data/v1"
RESEARCH_CONTRACT = "northstar-table-files/v1"
CUSTOMER_RESTRICTIONS = (None, "public", "customer_facing")


def usage_allowed(metadata):
    return (
        metadata.get("publication_approved") is True
        and metadata.get("usage_restriction") in CUSTOMER_RESTRICTIONS
        and metadata.get("scope_id") != RESEARCH
    )


def blocks_customer_use(metadata):
    approval = metadata.get("publication_approved")
    return (
        (approval is not None and approval is not True)
        or metadata.get("usage_restriction") not in CUSTOMER_RESTRICTIONS
        or metadata.get("scope_id") == RESEARCH
    )


def eligible_release(release):
    return (
        release.validation_state == "validated"
        and release.contract_version == PREPARED_CONTRACT
        and not blocks_customer_use(release.validation_summary)
    )


def customer_permission(release, cutoff, *, configuration=None):
    """Return evidence for a live read, subject to current revocation."""
    if not eligible_release(release) or blocks_customer_use(configuration or {}):
        return None
    decision = (
        ReleaseUseDecision.objects.filter(release=release).order_by("-id").first()
    )
    if decision:
        if decision.approved and decision.recorded_at <= cutoff:
            return {
                "decision_id": str(decision.pk),
                "attribution": decision.attribution,
            }
        return None
    if usage_allowed(release.validation_summary) and release.validated_at <= cutoff:
        return {
            "decision_id": None,
            "attribution": release.validation_summary.get("attribution"),
        }
    return None
