import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.db.utils import ProgrammingError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from appointments.models import AppointmentMA
from common.exceptions import E_VALIDATION

User = get_user_model()


class _QueryStub:
    """Lightweight queryset stub that supports chaining filter/ordering calls."""

    def __init__(self, items):
        self._items = list(items)

    def select_related(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def filter(self, *args, **kwargs):
        return self

    def __getitem__(self, key):
        return self._items[key]


class AppointmentAdminViewTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="StrongPass123!",
            role=User.Roles.ADMIN,
        )
        self.client.force_login(self.admin)

        now = timezone.now()
        self.availability = SimpleNamespace(
            start_time=now,
            end_time=now + timedelta(hours=1),
            doctor=SimpleNamespace(id=2, name="Dr Example", email="doc@example.com", specialty_id=5),
            clinic=SimpleNamespace(clinic_id=3, name="City Clinic", address="123 St", phone="555"),
        )
        self.appointment = SimpleNamespace(
            id=10,
            status="Waiting",
            billing_status="Pending",
            fee=120.0,
            currency="AUD",
            paid_at=None,
            created_at=now,
            cancelled_at=None,
            cancelled_by_id=None,
            cancellation_reason=None,
            updated_at=None,
            availability=self.availability,
            patient=SimpleNamespace(id=4, name="Pat Example", email="pat@example.com", phone="321"),
            specialty=SimpleNamespace(id=9, name="Dentistry", fee=120.0),
            save=MagicMock(),
        )
        self.appointment.refresh_from_db = MagicMock()

    def test_admin_appointment_list_returns_serialized_payload(self):
        queryset = _QueryStub([self.appointment])

        with patch("appointments.views.AppointmentMA.objects") as mock_objects:
            mock_objects.select_related.return_value = queryset
            response = self.client.get(
                reverse("admin-appointment-list"),
                {
                    "status": "waiting",
                    "billingStatus": "pending",
                    "doctor_id": str(self.availability.doctor.id),
                    "patient": "Pat",
                    "start_date": timezone.now().date().isoformat(),
                    "end_date": timezone.now().date().isoformat(),
                    "limit": "10",
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["meta"]["count"], 1)
        self.assertEqual(payload["data"][0]["doctor"]["email"], "doc@example.com")
        self.assertEqual(payload["data"][0]["specialty"]["name"], "Dentistry")

    def test_admin_appointment_list_handles_missing_legacy_tables(self):
        error = ProgrammingError('relation "appointments" does not exist')
        error.pgcode = "42P01"

        mock_objects = MagicMock()
        mock_queryset = MagicMock()
        mock_queryset.order_by.return_value = mock_queryset
        mock_queryset.__getitem__.side_effect = error
        mock_objects.select_related.return_value = mock_queryset

        with patch("appointments.views.AppointmentMA.objects", mock_objects):
            response = self.client.get(reverse("admin-appointment-list"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["data"], [])
        self.assertIn("warning", payload["meta"])

    def test_admin_appointment_detail_get_and_update(self):
        with patch("appointments.views.AppointmentMA.objects") as mock_objects:
            mock_qs = MagicMock()
            mock_qs.get.return_value = self.appointment
            mock_objects.select_related.return_value = mock_qs

            get_response = self.client.get(reverse("admin-appointment-detail", args=[self.appointment.id]))
            self.assertEqual(get_response.status_code, 200)

            patch_response = self.client.patch(
                reverse("admin-appointment-detail", args=[self.appointment.id]),
                data=json.dumps(
                    {
                        "status": "finished",
                        "billingStatus": "paid",
                        "fee": 150,
                        "currency": "USD",
                        "paidAt": timezone.now().isoformat(),
                    }
                ),
                content_type="application/json",
            )

        self.assertEqual(patch_response.status_code, 200)
        body = patch_response.json()["data"]
        self.assertEqual(body["status"], "finished")
        self.assertEqual(body["billingStatus"], "paid")
        self.assertEqual(body["fee"], 150.0)
        self.appointment.save.assert_called_once()

    def test_admin_appointment_detail_validates_status(self):
        with patch("appointments.views.AppointmentMA.objects") as mock_objects:
            mock_qs = MagicMock()
            mock_qs.get.return_value = self.appointment
            mock_objects.select_related.return_value = mock_qs

            response = self.client.patch(
                reverse("admin-appointment-detail", args=[self.appointment.id]),
                data=json.dumps({"status": "invalid"}),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], E_VALIDATION)

    def test_admin_appointment_list_validation_errors(self):
        queryset = _QueryStub([])
        with patch("appointments.views.AppointmentMA.objects") as mock_objects:
            mock_objects.select_related.return_value = queryset
            response = self.client.get(reverse("admin-appointment-list"), {"status": "invalid"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], E_VALIDATION)

        with patch("appointments.views.AppointmentMA.objects") as mock_objects:
            mock_objects.select_related.return_value = queryset
            response = self.client.get(reverse("admin-appointment-list"), {"limit": "0"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], E_VALIDATION)

    def test_admin_appointment_detail_not_found_and_payload_errors(self):
        with patch("appointments.views.AppointmentMA.objects") as mock_objects:
            mock_qs = MagicMock()
            mock_qs.get.side_effect = AppointmentMA.DoesNotExist
            mock_objects.select_related.return_value = mock_qs
            response = self.client.get(reverse("admin-appointment-detail", args=[999]))
        self.assertEqual(response.status_code, 404)

        with patch("appointments.views.AppointmentMA.objects") as mock_objects:
            mock_qs = MagicMock()
            mock_qs.get.return_value = self.appointment
            mock_objects.select_related.return_value = mock_qs

            invalid_payloads = [
                ("[]", "application/json"),
                (json.dumps({"billingStatus": ""}), "application/json"),
                (json.dumps({"fee": "abc"}), "application/json"),
                (json.dumps({"fee": -5}), "application/json"),
                (json.dumps({"currency": ""}), "application/json"),
                (json.dumps({"paidAt": "not-a-date"}), "application/json"),
            ]
            for body, content_type in invalid_payloads:
                response = self.client.patch(
                    reverse("admin-appointment-detail", args=[self.appointment.id]),
                    data=body,
                    content_type=content_type,
                )
                self.assertEqual(response.status_code, 400)

    def test_admin_appointment_detail_autosets_paid_timestamp(self):
        appointment = self.appointment
        appointment.billing_status = "Pending"
        appointment.paid_at = None
        with patch("appointments.views.AppointmentMA.objects") as mock_objects, patch(
            "appointments.views.timezone.now", return_value=timezone.now()
        ) as mock_now:
            mock_qs = MagicMock()
            mock_qs.get.return_value = appointment
            mock_objects.select_related.return_value = mock_qs

            response = self.client.patch(
                reverse("admin-appointment-detail", args=[appointment.id]),
                data=json.dumps({"billingStatus": "paid"}),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["billingStatus"], "paid")
        self.assertIsNotNone(appointment.paid_at)
