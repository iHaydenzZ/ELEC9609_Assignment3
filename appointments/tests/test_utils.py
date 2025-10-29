import json
from datetime import timedelta
from types import SimpleNamespace

from django.test import RequestFactory, SimpleTestCase
from django.utils import timezone

from appointments.views import (
    _local_iso,
    _json_body,
    _ensure_admin,
    _serialize_appointment,
)
from common.exceptions import DomainError, E_AUTH_REQUIRED, E_FORBIDDEN


class AppointmentViewHelperTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_local_iso_handles_naive_and_aware_datetimes(self):
        now = timezone.now()
        naive = now.replace(tzinfo=None)
        self.assertIsNone(_local_iso(None))
        self.assertIn("T", _local_iso(naive))

    def test_json_body_handles_invalid_payload(self):
        request = self.factory.post("/", data="not json", content_type="application/json")
        request._body = b"not json"
        with self.assertRaises(DomainError):
            _json_body(request)

    def test_json_body_returns_dict(self):
        payload = {"foo": "bar"}
        request = self.factory.post("/", data=payload, content_type="application/json")
        request._body = json.dumps(payload).encode("utf-8")
        self.assertEqual(_json_body(request), payload)

    def test_json_body_returns_empty_dict_when_body_missing(self):
        request = self.factory.post("/", data={}, content_type="application/json")
        request._body = b""
        self.assertEqual(_json_body(request), {})

    def test_ensure_admin_requires_authenticated_admin(self):
        not_auth = SimpleNamespace(user=SimpleNamespace(is_authenticated=False))
        with self.assertRaises(DomainError) as exc:
            _ensure_admin(not_auth)
        self.assertEqual(exc.exception.code, E_AUTH_REQUIRED)

        not_admin = SimpleNamespace(user=SimpleNamespace(is_authenticated=True, role="Patient"))
        with self.assertRaises(DomainError) as exc2:
            _ensure_admin(not_admin)
        self.assertEqual(exc2.exception.code, E_FORBIDDEN)

    def test_serialize_appointment_builds_nested_payload(self):
        now = timezone.now()
        clinic = SimpleNamespace(clinic_id=2, name="City Clinic", address="123", phone="555")
        doctor = SimpleNamespace(id=3, name="Dr Example", email="doc@example.com", gender="Male", specialty_id=9)
        patient = SimpleNamespace(id=4, name="Pat", email="pat@example.com", phone="123")
        specialty = SimpleNamespace(id=1, name="Dentistry", fee=100.0)
        availability = SimpleNamespace(
            start_time=now,
            end_time=now + timedelta(minutes=30),
            doctor=doctor,
            clinic=clinic,
        )
        appointment = SimpleNamespace(
            id=10,
            status="Waiting",
            billing_status="Pending",
            fee=100.0,
            currency="AUD",
            paid_at=None,
            created_at=now,
            cancelled_at=None,
            cancelled_by_id=None,
            cancellation_reason=None,
            updated_at=None,
            patient=patient,
            availability=availability,
            specialty=specialty,
        )
        payload = _serialize_appointment(appointment)
        self.assertEqual(payload["doctor"]["name"], "Dr Example")
        self.assertEqual(payload["clinic"]["name"], "City Clinic")
