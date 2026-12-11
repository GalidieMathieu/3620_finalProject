"""User-authorized workspace export and erasure."""

import json

from django.contrib.auth import get_user_model, logout
from django.core import serializers as django_serializers
from django.db import transaction
from django.db.models import ProtectedError
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import rotate_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_variables
from django.views.decorators.http import require_POST

from apps.simulation import models as simulation
from apps.simulation.services import erase_owner_data
from apps.session_authentication import session_matches

from . import models
from .session import MAX_PASSWORD_LENGTH, api_body, rate_limit, session_response

MAX_EXPORT_BYTES = 8 * 1024 * 1024
EXPORT_MODELS = (
    models.Profile, models.FinancialAccount, models.AccountBalance, models.IncomeStream,
    models.Expense, models.LiabilityTerms, models.Goal, models.Budget, models.BudgetLine,
    models.GoalAllocation, models.TaxProfile, models.Position, models.ProductQuote, models.Property,
    models.PropertyUnit, models.PropertyReference, models.PropertyQuote, models.PropertyCost,
    simulation.Scenario, simulation.Revision, simulation.MarketInput, simulation.RuleEvidence,
    simulation.Run, simulation.Result, simulation.Comparison, simulation.ComparisonItem,
)


@sensitive_variables()
def verified_owner(request, scope):
    if not request.user.is_authenticated:
        return None, JsonResponse({"detail": "Sign in to continue."}, status=401)
    if not session_matches(request, request.user):
        return None, JsonResponse({"detail": "Your active account changed. Refresh your session."}, status=403)
    error = rate_limit(scope, request.user.pk, 6, 900)
    if error is not None:
        return None, error
    body, error = api_body(request, {"password": MAX_PASSWORD_LENGTH})
    if error is not None:
        return None, error
    user = get_user_model().objects.select_for_update().filter(pk=request.user.pk, is_active=True).first()
    if not user:
        return None, JsonResponse({"detail": "Your session expired. Sign in again."}, status=401)
    if not user.check_password(body["password"]):
        return None, JsonResponse({"detail": "Current password is incorrect."}, status=400)
    return user, None


@require_POST
@never_cache
@csrf_protect
@sensitive_variables()
@transaction.atomic
def export_data(request):
    user, error = verified_owner(request, "data-export")
    if error is not None:
        return error
    chunks = ['{"user":', json.dumps({
        "username": user.username, "email": user.email, "joined_at": user.date_joined.isoformat(),
    }), ',"records":[']
    total = sum(len(chunk.encode("utf-8")) for chunk in chunks)
    separator = ""
    for model in EXPORT_MODELS:
        for row in model.objects.filter(owner_user=user).order_by("pk").iterator(chunk_size=20):
            record = django_serializers.serialize("json", [row])[1:-1]
            total += len(record.encode("utf-8")) + len(separator)
            if total + 2 > MAX_EXPORT_BYTES:
                return JsonResponse({"detail": "This export is too large for an interactive download."}, status=409)
            chunks.extend((separator, record))
            separator = ","
    chunks.append("]}")
    response = HttpResponse("".join(chunks), content_type="application/json")
    response["Content-Disposition"] = 'attachment; filename="northstar-data.json"'
    return response


@require_POST
@never_cache
@csrf_protect
@sensitive_variables()
@transaction.atomic
def delete_account(request):
    user, error = verified_owner(request, "account-erasure")
    if error is not None:
        return error
    if user.is_staff or user.is_superuser or models.EvidenceDocument.objects.filter(owner_user=user).exists():
        return JsonResponse({"detail": "This account requires an assisted deletion."}, status=409)
    try:
        with transaction.atomic():
            erase_owner_data(user)
            user.delete()
    except ProtectedError:
        return JsonResponse({"detail": "This account requires an assisted deletion."}, status=409)
    logout(request)
    rotate_token(request)
    return session_response(request)
