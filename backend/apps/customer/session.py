"""JSON access to Northstar's existing Django account sessions."""

import json

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
from django.core.exceptions import RequestDataTooBig
from django.http import JsonResponse
from django.middleware.csrf import get_token, rotate_token
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_variables
from django.views.decorators.http import require_http_methods, require_POST
from django.views.csrf import csrf_failure as django_csrf_failure

from apps.session_authentication import session_matches

from .classroom import classroom_accounts

MAX_PASSWORD_LENGTH = 1024


def csrf_failure(request, reason=""):
    if request.path.startswith("/api/"):
        response = JsonResponse({"detail": "Security token expired or missing. Refresh and try again."}, status=403)
        response["Cache-Control"] = "no-store, private"
        return response
    return django_csrf_failure(request, reason=reason)


@sensitive_variables()
def api_body(request, fields, limit=8192):
    if request.content_type != "application/json":
        return None, JsonResponse({"detail": "Use application/json."}, status=415)
    try:
        raw = request.body
        body = json.loads(raw) if len(raw) <= limit else None
    except (RequestDataTooBig, ValueError, RecursionError):
        body = None
    if not isinstance(body, dict) or set(body) != set(fields) or any(
        not isinstance(body[field], str) or not 1 <= len(body[field]) <= maximum
        for field, maximum in fields.items()
    ):
        return None, JsonResponse({"detail": "Supply valid values for all required fields."}, status=400)
    try:
        for value in body.values():
            if "\x00" in value:
                raise ValueError
            value.encode("utf-8")
    except ValueError:
        return None, JsonResponse({"detail": "Supply valid text for all required fields."}, status=400)
    return body, None


def rate_limit(scope, identity, maximum, seconds):
    key = "customer-rate:" + salted_hmac(scope, str(identity), algorithm="sha256").hexdigest()
    if cache.add(key, 1, seconds):
        return None
    try:
        count = cache.incr(key)
    except ValueError:
        cache.add(key, 1, seconds)
        return None
    if count > maximum:
        response = JsonResponse({"detail": "Too many attempts. Try again later."}, status=429)
        response["Retry-After"] = str(seconds)
        return response
    return None


def session_response(request, status=200):
    authenticated = request.user.is_authenticated
    return JsonResponse({
        "authenticated": authenticated,
        "csrf_token": get_token(request),
        "user": {"id": request.user.pk, "username": request.user.get_username()} if authenticated else None,
        "classroom_available": settings.DEBUG and not authenticated and classroom_accounts().exists(),
    }, status=status)


@require_POST
@never_cache
@csrf_protect
def classroom_session(request):
    if not settings.DEBUG or request.headers.get("Origin") not in settings.LOCAL_FRONTEND_ORIGINS:
        return JsonResponse({"detail": "Classroom sign-in is unavailable."}, status=404)
    if request.user.is_authenticated:
        return JsonResponse({"detail": "Sign out before opening the classroom account."}, status=409)
    limited = rate_limit("classroom-login", request.META.get("REMOTE_ADDR", ""), 30, 300)
    if limited is not None:
        return limited
    user = classroom_accounts().first()
    if user is None:
        return JsonResponse({"detail": "Classroom sign-in is unavailable."}, status=404)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return session_response(request)


@require_http_methods(["GET", "POST", "DELETE"])
@never_cache
@csrf_protect
@sensitive_variables()
def session(request):
    if request.method == "POST":
        credentials, error = api_body(request, {"username": 150, "password": MAX_PASSWORD_LENGTH})
        if error is not None:
            return error
        error = rate_limit("login-source", request.META.get("REMOTE_ADDR", ""), 60, 300)
        if error is None:
            error = rate_limit("login-identifier", credentials["username"].casefold(), 10, 300)
        if error is not None:
            return error
        user = authenticate(request, **credentials)
        if user is None:
            return JsonResponse({"detail": "Invalid credentials."}, status=401)
        if request.user.pk == user.pk:
            request.session.cycle_key()
        login(request, user)
    elif request.method == "DELETE":
        if request.user.is_authenticated and not session_matches(request, request.user):
            return JsonResponse({"detail": "Your active account changed. Refresh your session."}, status=403)
        logout(request)
        rotate_token(request)
    return session_response(request)
