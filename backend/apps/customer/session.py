"""JSON access to Northstar's existing Django account sessions."""

import json

from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import RequestDataTooBig
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods


@require_http_methods(["GET", "POST", "DELETE"])
@never_cache
@csrf_protect
def session(request):
    if request.method == "POST":
        if request.content_type != "application/json":
            return JsonResponse({"detail": "Use application/json."}, status=415)
        try:
            body = request.body
            credentials = json.loads(body) if len(body) <= 4096 else None
        except (RequestDataTooBig, ValueError, RecursionError):
            credentials = None
        if (
            not isinstance(credentials, dict)
            or set(credentials) != {"username", "password"}
            or not isinstance(credentials["username"], str)
            or not isinstance(credentials["password"], str)
            or not 1 <= len(credentials["username"]) <= 150
            or not 1 <= len(credentials["password"]) <= 1024
        ):
            return JsonResponse({"detail": "Supply username and password."}, status=400)
        user = authenticate(request, **credentials)
        if user is None:
            return JsonResponse({"detail": "Invalid credentials."}, status=401)
        login(request, user)
    elif request.method == "DELETE":
        logout(request)
    return JsonResponse(
        {
            "authenticated": request.user.is_authenticated,
            "csrf_token": get_token(request),
        }
    )
