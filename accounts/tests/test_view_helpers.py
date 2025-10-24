import json
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.test import RequestFactory, SimpleTestCase, TestCase

from accounts.views import (
    _json_body,
    _require_fields,
    _ensure_admin,
    _serialize_doctor_profile,
    ping,
)
from common.exceptions import DomainError, E_AUTH_REQUIRED, E_FORBIDDEN


User = get_user_model()


class AccountsViewHelperTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_json_body_empty_returns_dict(self):
        request = self.factory.post("/", content_type="application/json")
        request._body = b""
        self.assertEqual(_json_body(request), {})

    def test_json_body_invalid_raises_domain_error(self):
        request = self.factory.post("/", data="not-json", content_type="application/json")
        request._body = b"not-json"
        with self.assertRaises(DomainError):
            _json_body(request)
        request = self.factory.post("/", data={}, content_type="application/json")
        request._body = json.dumps({"name": "Alice"}).encode("utf-8")
        self.assertEqual(_json_body(request), {"name": "Alice"})

    def test_require_fields_raises_on_missing(self):
        with self.assertRaises(DomainError):
            _require_fields({"name": "Alice"}, ["name", "email"])

    def test_ensure_admin_requires_authentication(self):
        request = SimpleNamespace(user=SimpleNamespace(is_authenticated=False))
        with self.assertRaises(DomainError) as err:
            _ensure_admin(request)
        self.assertEqual(err.exception.code, E_AUTH_REQUIRED)

    def test_ensure_admin_requires_role(self):
        request = SimpleNamespace(user=SimpleNamespace(is_authenticated=True, role=User.Roles.PATIENT))
        with self.assertRaises(DomainError) as err:
            _ensure_admin(request)
        self.assertEqual(err.exception.code, E_FORBIDDEN)

    def test_ensure_admin_returns_admin_user(self):
        admin = SimpleNamespace(is_authenticated=True, role=User.Roles.ADMIN)
        request = SimpleNamespace(user=admin)
        self.assertIs(_ensure_admin(request), admin)

    def test_serialize_doctor_profile_includes_specialty(self):
        specialty = SimpleNamespace(id=3, name="Orthodontics", description="Braces", fee=150.0)
        doctor = SimpleNamespace(
            id=1,
            name="Dr Example",
            email="doc@example.com",
            phone="123",
            gender="Female",
            role="Doctor",
            specialty=specialty,
        )
        payload = _serialize_doctor_profile(doctor)
        self.assertEqual(payload["specialty"]["name"], "Orthodontics")


class PingViewTests(TestCase):
    def test_ping_returns_ok_payload(self):
        response = self.client.get("/api/ping")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
