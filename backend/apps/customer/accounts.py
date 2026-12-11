"""Account lifecycle endpoints using Django's password and session primitives."""

import logging

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model, login, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm, UserCreationForm, UsernameField
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import rotate_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_variables
from django.views.decorators.http import require_POST

from apps.session_authentication import session_matches

from .models import Profile
from .session import MAX_PASSWORD_LENGTH, api_body, rate_limit, session_response

User = get_user_model()
logger = logging.getLogger(__name__)
MAX_RESET_TOKEN_LENGTH = 128


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(max_length=254)
    preferred_name = forms.CharField(max_length=150)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "email", "preferred_name")

def invalid_form(form):
    return JsonResponse(
        {key: [str(message) for message in messages] for key, messages in form.errors.items()},
        status=400,
    )


@require_POST
@never_cache
@csrf_protect
@sensitive_variables()
def register(request):
    limited = rate_limit("registration", request.META.get("REMOTE_ADDR", ""), 8, 900)
    if limited is not None:
        return limited
    body, error = api_body(request, {
        "username": 150, "email": 254, "preferred_name": 150,
        "password1": MAX_PASSWORD_LENGTH, "password2": MAX_PASSWORD_LENGTH,
    })
    if error is not None:
        return error
    form = RegistrationForm(body)
    if not form.is_valid():
        return invalid_form(form)
    try:
        with transaction.atomic():
            user = form.save()
            Profile.objects.create(owner_user=user, preferred_name=form.cleaned_data["preferred_name"])
    except IntegrityError:
        if User.objects.filter(username=form.cleaned_data["username"]).exists():
            return JsonResponse({"username": ["Choose a different username."]}, status=400)
        raise
    login(request, user)
    return session_response(request, 201)


class RecoveryForm(forms.Form):
    username = UsernameField(max_length=150)
    email = forms.EmailField(max_length=254)


@require_POST
@never_cache
@csrf_protect
@sensitive_variables()
def request_recovery(request):
    limited = rate_limit("reset-request", request.META.get("REMOTE_ADDR", ""), 12, 900)
    if limited is not None:
        return limited
    body, error = api_body(request, {"username": 150, "email": 254})
    if error is not None:
        return error
    form = RecoveryForm(body)
    if form.is_valid():
        user = User.objects.filter(username=form.cleaned_data["username"], is_active=True).first()
        if user and user.has_usable_password() and user.email.casefold() == form.cleaned_data["email"].casefold():
            token = default_token_generator.make_token(user)
            link = f"{settings.PUBLIC_APP_ORIGIN}/reset-password#{user.pk}/{token}"
            try:
                send_mail(
                    "Reset your Northstar password",
                    f"Open this link within one hour to reset your password:\n\n{link}\n\n"
                    "You can ignore this message if you did not request a reset.",
                    None, [user.email],
                )
            except (OSError, ValueError):
                logger.warning("Northstar password recovery email delivery failed")
    return JsonResponse({"detail": "If those details match an account, a password reset link will be sent."})


@require_POST
@never_cache
@csrf_protect
@sensitive_variables()
def reset_password(request):
    limited = rate_limit("reset-confirm", request.META.get("REMOTE_ADDR", ""), 20, 900)
    if limited is not None:
        return limited
    body, error = api_body(request, {
        "user_id": 19, "token": MAX_RESET_TOKEN_LENGTH,
        "password1": MAX_PASSWORD_LENGTH, "password2": MAX_PASSWORD_LENGTH,
    })
    if error is not None:
        return error
    uid = body["user_id"]
    with transaction.atomic():
        user = None
        if uid.isascii() and uid.isdecimal() and int(uid) <= 9223372036854775807:
            user = User.objects.select_for_update().filter(pk=int(uid), is_active=True).first()
        if not user or not default_token_generator.check_token(user, body["token"]):
            return JsonResponse({"detail": "This reset link is invalid or expired."}, status=400)
        form = SetPasswordForm(user, {"new_password1": body["password1"], "new_password2": body["password2"]})
        if not form.is_valid():
            return invalid_form(form)
        form.save()
    return JsonResponse({"detail": "Password changed. Sign in with your new password."})


@require_POST
@never_cache
@csrf_protect
@sensitive_variables()
def change_password(request):
    if not request.user.is_authenticated:
        return JsonResponse({"detail": "Sign in to change your password."}, status=401)
    if not session_matches(request, request.user):
        return JsonResponse({"detail": "Your active account changed. Refresh your session."}, status=403)
    limited = rate_limit("password-change", request.user.pk, 8, 900)
    if limited is not None:
        return limited
    body, error = api_body(request, {
        field: MAX_PASSWORD_LENGTH for field in ("old_password", "new_password1", "new_password2")
    })
    if error is not None:
        return error
    with transaction.atomic():
        user = User.objects.select_for_update().filter(pk=request.user.pk, is_active=True).first()
        if not user:
            return JsonResponse({"detail": "Your session expired. Sign in again."}, status=401)
        form = PasswordChangeForm(user, body)
        if not form.is_valid():
            return invalid_form(form)
        form.save()
        update_session_auth_hash(request, user)
        rotate_token(request)
    return session_response(request)
