from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import DoctorMA


User = get_user_model()


class AppointmentEndpointValidationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="UltraSecure123!",
            role=User.Roles.ADMIN,
        )

    def test_available_summary_requires_date(self):
        response = self.client.get("/api/appointments/available-summary")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["ok"])

    def test_available_summary_rejects_invalid_date(self):
        response = self.client.get("/api/appointments/available-summary", {"date": "invalid-date"})
        self.assertEqual(response.status_code, 400)
        body = response.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "VALIDATION_ERROR")

    def test_doctor_available_slots_requires_doctor_id(self):
        response = self.client.get("/api/appointments/doctor-available-slots", {"date": "2024-05-01"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["ok"])

    def test_doctor_available_slots_rejects_non_integer_doctor_id(self):
        response = self.client.get(
            "/api/appointments/doctor-available-slots",
            {"date": "2024-05-01", "doctor_id": "abc"},
        )
        self.assertEqual(response.status_code, 400)
        body = response.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "VALIDATION_ERROR")

    def test_doctor_available_slots_returns_not_found_for_unknown_doctor(self):
        with patch("appointments.views.DoctorMA.objects.get", side_effect=DoctorMA.DoesNotExist):
            response = self.client.get(
                "/api/appointments/doctor-available-slots",
                {"date": "2024-05-01", "doctor_id": "123"},
            )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.json()["ok"])

    def test_admin_appointment_list_requires_authentication(self):
        response = self.client.get("/api/admin/appointments")
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.json()["ok"])

    def test_admin_appointment_list_enforces_admin_role(self):
        patient = User.objects.create_user(
            username="patient@example.com",
            email="patient@example.com",
            password="UltraSecure123!",
            role=User.Roles.PATIENT,
        )
        self.client.force_login(patient)
        response = self.client.get("/api/admin/appointments")
        self.assertEqual(response.status_code, 403)
        self.assertFalse(response.json()["ok"])

    def test_admin_appointment_list_allows_admin(self):
        self.client.force_login(self.admin)
        mock_manager = MagicMock()
        mock_select_related = MagicMock()
        mock_ordered = MagicMock()
        mock_ordered.__getitem__.return_value = []
        mock_select_related.order_by.return_value = mock_ordered
        mock_manager.select_related.return_value = mock_select_related

        with patch("appointments.views.AppointmentMA.objects", mock_manager):
            response = self.client.get("/api/admin/appointments")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertIn("data", body)

    def test_doctor_schedule_requires_login_without_doctor_id(self):
        response = self.client.get("/api/appointments/doctor-schedule")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"]["code"], "AUTH_REQUIRED")

    def test_doctor_schedule_validates_doctor_id_integer(self):
        response = self.client.get("/api/appointments/doctor-schedule", {"doctor_id": "abc"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
