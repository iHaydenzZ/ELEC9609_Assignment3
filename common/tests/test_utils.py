import json
from types import SimpleNamespace

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.test import RequestFactory, SimpleTestCase
from django.test.utils import override_settings
from django.utils import timezone

from common.auth import require_auth, require_doctor, require_patient, require_role
from common.exceptions import DomainError, E_AUTH_REQUIRED, E_FORBIDDEN, E_VALIDATION, E_NOT_FOUND
from common.http import get_int, get_str, paginate_qs
from common.middleware import ApiExceptionMiddleware, SessionIdleTimeoutMiddleware
from common.password_validators import StrongPasswordValidator
from common.responses import ok


class DummySession(dict):
    """Lightweight session stub exposing the bits our middleware touches."""

    def __init__(self, expiry, **initial):
        super().__init__(**initial)
        self._expiry = expiry
        self.flushed = False

    def get_expiry_age(self):
        return self._expiry

    def flush(self):
        self.flushed = True


class DummyQuerySet:
    """Simplified queryset for paginate_qs tests."""

    def __init__(self, items):
        self._items = list(items)

    def count(self):
        return len(self._items)

    def __getitem__(self, key):
        return self._items[key]


class HttpHelpersTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_get_int_parses_and_clamps_bounds(self):
        request = self.factory.get("/?page=5")
        value = get_int(request, "page", default=1, lo=2, hi=4)
        self.assertEqual(value, 4)

    def test_get_int_falls_back_to_default_when_invalid(self):
        request = self.factory.get("/?page=not-a-number")
        value = get_int(request, "page", default=3, lo=1, hi=10)
        self.assertEqual(value, 3)

    def test_get_str_trims_whitespace(self):
        request = self.factory.get("/?search=%20Sydney%20")
        self.assertEqual(get_str(request, "search"), "Sydney")

    def test_paginate_qs_returns_slice_and_meta(self):
        qs = DummyQuerySet([1, 2, 3, 4, 5])
        items, meta = paginate_qs(qs, page=2, page_size=2)
        self.assertEqual(items, [3, 4])
        self.assertEqual(meta, {"page": 2, "page_size": 2, "total": 5})


class AuthDecoratorTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def _json(self, response):
        return json.loads(response.content.decode("utf-8"))

    def test_require_auth_blocks_anonymous(self):
        request = self.factory.get("/")
        request.user = SimpleNamespace(is_authenticated=False)

        @require_auth
        def view(_request):
            return ok({"hello": "world"})

        response = view(request)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self._json(response)["error"]["code"], E_AUTH_REQUIRED)

    def test_require_role_enforces_role(self):
        request = self.factory.get("/")
        request.user = SimpleNamespace(is_authenticated=True, role="Patient")

        @require_role("Doctor")
        def view(_request):
            return ok({"allowed": True})

        response = view(request)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self._json(response)["error"]["code"], E_FORBIDDEN)

    def test_require_doctor_allows_matching_role(self):
        request = self.factory.get("/")
        request.user = SimpleNamespace(is_authenticated=True, role="DOCTOR")

        @require_doctor
        def view(_request):
            return ok({"allowed": True})

        response = view(request)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self._json(response)["ok"])

    def test_require_patient_allows_patient_role(self):
        request = self.factory.get("/")
        request.user = SimpleNamespace(is_authenticated=True, role="PATIENT")

        @require_patient
        def view(_request):
            return ok({"allowed": True})

        response = view(request)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self._json(response)["ok"])

    def test_require_patient_blocks_non_patient(self):
        request = self.factory.get("/")
        request.user = SimpleNamespace(is_authenticated=True, role="DOCTOR")

        @require_patient
        def view(_request):
            return ok({})

        response = view(request)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self._json(response)["error"]["code"], E_FORBIDDEN)


class StrongPasswordValidatorTests(SimpleTestCase):
    def test_validator_rejects_weak_passwords(self):
        validator = StrongPasswordValidator(min_length=12)
        with self.assertRaises(ValidationError) as exc:
            validator.validate("short")
        messages = exc.exception.messages
        self.assertIn("at least 12 characters", messages[0])

    def test_validator_accepts_complex_password(self):
        validator = StrongPasswordValidator(min_length=8)
        validator.validate("ValidPass123!")

    def test_help_text_mentions_requirements(self):
        validator = StrongPasswordValidator()
        self.assertIn("12 characters", validator.get_help_text())

    def test_validator_rejects_repeated_characters(self):
        validator = StrongPasswordValidator(min_length=12)
        with self.assertRaises(ValidationError):
            validator.validate("AAAValid123!!")


class ApiExceptionMiddlewareTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = ApiExceptionMiddleware(lambda request: ok({}))
        self.request = self.factory.get("/")

    def _json(self, response):
        return json.loads(response.content.decode("utf-8"))

    def test_domain_error_returns_json(self):
        err = DomainError(E_VALIDATION, "Broken", status=422)
        response = self.middleware.process_exception(self.request, err)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self._json(response)["error"]["code"], E_VALIDATION)

    def test_http404_translates_to_not_found(self):
        response = self.middleware.process_exception(self.request, Http404())
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self._json(response)["error"]["code"], E_NOT_FOUND)

    def test_permission_denied_translates(self):
        response = self.middleware.process_exception(self.request, PermissionDenied())
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self._json(response)["error"]["code"], E_FORBIDDEN)

    def test_validation_error_translates(self):
        response = self.middleware.process_exception(self.request, ValidationError("nope"))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self._json(response)["error"]["code"], E_VALIDATION)

    def test_other_exceptions_return_none(self):
        self.assertIsNone(self.middleware.process_exception(self.request, RuntimeError("boom")))


class SessionIdleTimeoutMiddlewareTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = SessionIdleTimeoutMiddleware(lambda request: ok({}))

    def _build_request(self, *, last_touch, first_login, expiry):
        request = self.factory.get("/")
        request.user = SimpleNamespace(is_authenticated=True)
        session = DummySession(
            expiry,
            _last_touch=last_touch,
            _first_login_ts=first_login,
        )
        request.session = session
        return request, session

    def test_flushes_when_idle_timeout_exceeded(self):
        now = timezone.now().timestamp()
        request, session = self._build_request(
            last_touch=now - 500,
            first_login=now - 100,
            expiry=100,
        )
        self.middleware.process_request(request)
        self.assertTrue(session.flushed)
        self.assertIn("_last_touch", session)

    @override_settings(ABSOLUTE_SESSION_TIMEOUT=200)
    def test_flushes_when_absolute_timeout_passed(self):
        now = timezone.now().timestamp()
        request, session = self._build_request(
            last_touch=now - 10,
            first_login=now - 500,
            expiry=1000,
        )
        self.middleware.process_request(request)
        self.assertTrue(session.flushed)
