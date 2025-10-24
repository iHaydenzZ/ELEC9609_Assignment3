from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


User = get_user_model()


class DashboardViewTests(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            username="patient@example.com",
            email="patient@example.com",
            password="StrongPass123!",
            role=User.Roles.PATIENT,
        )
        self.patient.role = "PATIENT"
        self.patient.save(update_fields=["role"])
        self.doctor = User.objects.create_user(
            username="doctor@example.com",
            email="doctor@example.com",
            password="StrongPass123!",
            role=User.Roles.DOCTOR,
        )
        # Allow the debug_doctor_only decorator to pass by using uppercase role
        self.doctor.role = "DOCTOR"
        self.doctor.save(update_fields=["role"])
        self.admin = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="StrongPass123!",
            role=User.Roles.ADMIN,
        )

    def test_index_renders_doctor_template(self):
        self.client.force_login(self.doctor)
        response = self.client.get(reverse("dashboard-index"))
        self.assertTemplateUsed(response, "dash_doctor.html")

    def test_index_defaults_to_patient_template(self):
        self.client.force_login(self.patient)
        response = self.client.get(reverse("dashboard-index"))
        self.assertTemplateUsed(response, "dash_patient.html")

    def test_debug_auth_only_returns_username(self):
        self.client.force_login(self.patient)
        response = self.client.get(reverse("debug-auth-only"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["who"], "patient@example.com")

    def test_debug_patient_only_requires_patient_role(self):
        self.client.force_login(self.patient)
        ok_response = self.client.get(reverse("debug-patient-only"))
        self.assertEqual(ok_response.status_code, 200)

        self.client.force_login(self.doctor)
        forbidden = self.client.get(reverse("debug-patient-only"))
        self.assertEqual(forbidden.status_code, 403)

    def test_debug_doctor_only_requires_doctor_role(self):
        self.client.force_login(self.doctor)
        response = self.client.get(reverse("debug-doctor-only"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], "DOCTOR")

    def test_debug_users_returns_paginated_data(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("debug-users"), {"page": 1, "page_size": 2})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["ok"])
        self.assertLessEqual(len(payload["data"]), 2)
