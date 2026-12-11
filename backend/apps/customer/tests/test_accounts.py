import json
import re
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from apps.customer.classroom import USERNAME
from apps.customer.models import Profile


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AccountTests(TestCase):
    password = "Peaks-and-rivers-note-724!"
    replacement = "Morning-journal-clouds-921!"
    credentials = {"username": "planner", "email": "planner@example.test"}

    def setUp(self):
        cache.clear()
        self.browser = Client(enforce_csrf_checks=True)
        self.bootstrap()

    def tearDown(self):
        cache.clear()

    def bootstrap(self):
        response = self.browser.get("/api/customer/session/")
        self.csrf = response.json()["csrf_token"]
        return response

    def post(self, path, data, token=True):
        headers = {"HTTP_X_CSRFTOKEN": self.csrf} if token else {}
        return self.browser.post("/api/customer/" + path, json.dumps(data), content_type="application/json", **headers)

    def signup(self):
        response = self.post("register/", {
            **self.credentials, "preferred_name": "Planner", "password1": self.password, "password2": self.password,
        })
        self.assertEqual(response.status_code, 201)
        self.csrf = response.json()["csrf_token"]
        return response

    def test_registration_login_logout_and_cookies(self):
        response = self.signup()
        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(int(cookie["max-age"]), 28800)
        self.assertEqual(bool(cookie["secure"]), settings.SESSION_COOKIE_SECURE)
        self.assertTrue(response.cookies[settings.CSRF_COOKIE_NAME]["httponly"])
        self.assertEqual(Profile.objects.get().preferred_name, "Planner")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(self.browser.delete("/api/customer/session/").status_code, 403)
        session_key = cookie.value
        response = self.browser.delete("/api/customer/session/", HTTP_X_CSRFTOKEN=self.csrf)
        self.assertFalse(response.json()["authenticated"])
        self.assertFalse(Session.objects.filter(session_key=session_key).exists())
        self.csrf = response.json()["csrf_token"]
        self.assertEqual(self.post("session/", {"username": "planner", "password": "wrong"}).status_code, 401)
        response = self.post("session/", {"username": "planner", "password": self.password})
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.cookies[settings.SESSION_COOKIE_NAME].value, session_key)
        Session.objects.filter(session_key=response.cookies[settings.SESSION_COOKIE_NAME].value).update(
            expire_date=timezone.now(),
        )
        self.assertFalse(self.bootstrap().json()["authenticated"])

    def test_anonymous_writes_require_csrf_and_reject_foreign_origin(self):
        for path in ("register/", "session/", "password/request/", "password/reset/", "password/change/"):
            self.assertEqual(self.post(path, {}, token=False).status_code, 403)
        response = self.browser.post(
            "/api/customer/session/", "{}", content_type="application/json",
            HTTP_X_CSRFTOKEN=self.csrf, HTTP_ORIGIN="https://unrelated.example.test",
        )
        self.assertEqual(response.status_code, 403)

    @override_settings(
        DEBUG=True, LOCAL_FRONTEND_ORIGINS=("http://localhost:5173",),
        CSRF_TRUSTED_ORIGINS=["http://localhost:5173", "https://trusted.example.test"],
    )
    def test_classroom_sign_in_is_scoped_to_the_seeded_local_account(self):
        path = "/api/customer/classroom-session/"
        headers = {"HTTP_ORIGIN": "http://localhost:5173", "HTTP_X_CSRFTOKEN": self.csrf}
        user = get_user_model().objects.create_user(USERNAME, email=f"{USERNAME}@example.test")
        profile = Profile.objects.create(owner_user=user)
        self.assertFalse(self.bootstrap().json()["classroom_available"])
        self.assertEqual(self.browser.post(path, **headers).status_code, 404)

        profile.onboarding_answers = {"classroom_demo": True}
        profile.save(update_fields=["onboarding_answers"])
        self.assertTrue(self.bootstrap().json()["classroom_available"])
        self.assertEqual(self.browser.post(path, HTTP_ORIGIN=headers["HTTP_ORIGIN"]).status_code, 403)
        self.assertEqual(self.browser.post(path, **{**headers, "HTTP_ORIGIN": "https://trusted.example.test"}).status_code, 404)
        with override_settings(DEBUG=False):
            self.assertEqual(self.browser.post(path, **headers).status_code, 404)

        other = get_user_model().objects.create_user("separate-owner")
        self.browser.force_login(other)
        self.bootstrap()
        self.assertEqual(self.browser.post(path, **{**headers, "HTTP_X_CSRFTOKEN": self.csrf}).status_code, 409)
        self.assertEqual(self.bootstrap().json()["user"]["id"], other.pk)

        self.browser.logout()
        self.bootstrap()
        response = self.browser.post(path, **{**headers, "HTTP_X_CSRFTOKEN": self.csrf})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["user"], {"id": user.pk, "username": USERNAME})
        self.assertNotIn("password", response.json())

    def test_registration_validation_and_duplicates(self):
        data = {**self.credentials, "preferred_name": "Planner", "password1": "123", "password2": "123"}
        self.assertEqual(self.post("register/", data).status_code, 400)
        self.assertFalse(get_user_model().objects.exists())
        self.signup()
        data.update(password1=self.password, password2=self.password)
        self.assertEqual(self.post("register/", data).status_code, 400)
        self.assertEqual(Profile.objects.count(), 1)

    def test_password_reset_response_and_single_use_token(self):
        self.signup()
        matching = self.post("password/request/", self.credentials)
        missing = self.post("password/request/", {**self.credentials, "username": "absent"})
        self.assertEqual(matching.json(), missing.json())
        self.assertEqual(len(mail.outbox), 1)
        uid, token = re.search(r"/reset-password#(\d+)/([\w-]+)", mail.outbox[0].body).groups()
        data = {"user_id": uid, "token": token, "password1": self.replacement, "password2": self.replacement}
        self.assertEqual(self.post("password/reset/", {**data, "token": "invalid"}).status_code, 400)
        self.assertEqual(self.post("password/reset/", data).status_code, 200)
        self.assertEqual(self.post("password/reset/", data).status_code, 400)
        self.assertFalse(self.bootstrap().json()["authenticated"])
        self.assertEqual(self.post("session/", {"username": "planner", "password": self.replacement}).status_code, 200)

    def test_password_change_requires_current_password_and_cycles_session(self):
        original = self.signup().cookies[settings.SESSION_COOKIE_NAME].value
        data = {"old_password": self.password, "new_password1": self.replacement, "new_password2": self.replacement}
        self.assertEqual(self.post("password/change/", {**data, "old_password": "wrong"}).status_code, 400)
        response = self.post("password/change/", data)
        self.assertTrue(response.json()["authenticated"])
        self.assertNotEqual(response.cookies[settings.SESSION_COOKIE_NAME].value, original)

    @patch("apps.customer.session.authenticate", return_value=None)
    def test_login_is_throttled(self, authenticate):
        for _ in range(10):
            self.assertEqual(self.post("session/", {"username": "planner", "password": "wrong"}).status_code, 401)
        self.assertEqual(self.post("session/", {"username": "planner", "password": "wrong"}).status_code, 429)
        self.assertEqual(authenticate.call_count, 10)
