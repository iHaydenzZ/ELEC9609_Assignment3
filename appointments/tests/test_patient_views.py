from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import PatientMA


User = get_user_model()


class _AppointmentQueryStub:
    def __init__(self, items):
        self._items = list(items)

    def select_related(self, *_, **__):
        return self

    def filter(self, *_, **__):
        return self

    def order_by(self, *_, **__):
        return self

    def count(self):
        return len(self._items)

    def __getitem__(self, key):
        return self._items[key]


class _AvailabilityQueryStub:
    def __init__(self, items):
        self._items = list(items)

    def select_related(self, *_, **__):
        return self

    def filter(self, *_, **__):
        return self

    def distinct(self):
        return self

    def order_by(self, *_, **__):
        return self

    def __iter__(self):
        return iter(self._items)


class AppointmentPatientViewTests(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            username="patient@example.com",
            email="patient@example.com",
            password="StrongPass123!",
            role=User.Roles.PATIENT,
        )
        self.client.force_login(self.patient)

    def test_list_my_appointments_serializes_results(self):
        patient_record = SimpleNamespace(id=8, email=self.patient.email)
        now = timezone.now()
        doctor = SimpleNamespace(id=3, name="Dr Smith", email="doc@example.com", specialty_id=5)
        clinic = SimpleNamespace(clinic_id=6, name="City Clinic", address="123 St", phone="555", opening_hours="9-5")
        availability = SimpleNamespace(
            start_time=now + timedelta(hours=1),
            end_time=now + timedelta(hours=2),
            doctor=doctor,
            clinic=clinic,
        )
        appointment = SimpleNamespace(
            id=11,
            status="Waiting",
            billing_status="Pending",
            fee=120.0,
            currency="AUD",
            created_at=now,
            availability=availability,
            patient=patient_record,
            specialty=SimpleNamespace(id=5, name="Dentistry"),
        )

        queryset = _AppointmentQueryStub([appointment])

        with patch("appointments.views.PatientMA.objects") as mock_patient, patch(
            "appointments.views.AppointmentMA.objects"
        ) as mock_appt:
            mock_patient.get.return_value = patient_record
            mock_appt.select_related.return_value = queryset

            response = self.client.get(reverse("appointment-my"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["data"][0]["doctor_name"], "Dr Smith")
        self.assertTrue(payload["meta"]["upcoming_only"])

    def test_list_my_appointments_validation_paths(self):
        self.client.logout()
        response = self.client.get(reverse("appointment-my"))
        self.assertEqual(response.status_code, 401)

        doctor_user = User.objects.create_user(
            username="doctor@example.com",
            email="doctor@example.com",
            password="StrongPass123!",
            role=User.Roles.DOCTOR,
        )
        self.client.force_login(doctor_user)
        response = self.client.get(reverse("appointment-my"))
        self.assertEqual(response.status_code, 403)

        self.client.logout()
        self.client.force_login(self.patient)
        with patch("appointments.views.PatientMA.objects.get", side_effect=PatientMA.DoesNotExist):
            response = self.client.get(reverse("appointment-my"))
        self.assertEqual(response.status_code, 404)

    def test_available_summary_groups_by_doctor(self):
        now = timezone.now()
        specialty = SimpleNamespace(id=5, name="Dentistry")
        doctor = SimpleNamespace(id=2, name="Dr Example", email="doc@example.com", specialty=specialty)
        clinic = SimpleNamespace(clinic_id=4, name="City Clinic", address="123 St")
        availability_one = SimpleNamespace(
            doctor=doctor,
            clinic=clinic,
            start_time=now + timedelta(hours=1),
            available=True,
        )
        availability_two = SimpleNamespace(
            doctor=doctor,
            clinic=clinic,
            start_time=now + timedelta(hours=3),
            available=True,
        )
        queryset = _AvailabilityQueryStub([availability_one, availability_two])

        extra_specialty = SimpleNamespace(id=7, name="Surgery", fee=200.0, description="Desc")

        with patch("appointments.views.AvailabilityMA.objects") as mock_avail, patch(
            "appointments.views.DoctorSpecialtyMA.objects"
        ) as mock_links:
            mock_avail.select_related.return_value = queryset

            link_qs = MagicMock()
            link_qs.filter.return_value = [SimpleNamespace(doctor_id=doctor.id, specialty=extra_specialty)]
            mock_links.select_related.return_value = link_qs

            response = self.client.get(
                reverse("appointment-available-summary"),
                {
                    "date": now.date().isoformat(),
                    "clinic": "City Clinic",
                    "specialty": str(specialty.id),
                    "doctor": "Example",
                },
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["data"][0]["remainingCount"], 2)
        names = [spec["name"] for spec in body["data"][0]["specialties"]]
        self.assertIn("Surgery", names)

    def test_available_summary_handles_numeric_filters_and_missing_doctors(self):
        now = timezone.now()
        specialty = SimpleNamespace(id=5, name="Dentistry")
        doctor = SimpleNamespace(id=3, name="Dr Example", email="doc@example.com", specialty=specialty)
        clinic = SimpleNamespace(clinic_id=9, name="Harbour Clinic", address="456 Road")
        availability_with_doctor = SimpleNamespace(
            doctor=doctor,
            clinic=clinic,
            start_time=now + timedelta(hours=2),
            available=True,
        )
        availability_without_doctor = SimpleNamespace(
            doctor=None,
            clinic=clinic,
            start_time=now + timedelta(hours=4),
            available=True,
        )
        queryset = _AvailabilityQueryStub([availability_without_doctor, availability_with_doctor])
        extra_specialty = SimpleNamespace(id=11, name="Surgery", fee=250.0, description="Desc")

        with patch("appointments.views.AvailabilityMA.objects") as mock_avail, patch(
            "appointments.views.DoctorSpecialtyMA.objects"
        ) as mock_links:
            mock_avail.select_related.return_value = queryset
            link_qs = MagicMock()
            link_qs.filter.return_value = [
                SimpleNamespace(doctor_id=doctor.id, specialty=extra_specialty),
                SimpleNamespace(doctor_id=doctor.id, specialty=None),
            ]
            mock_links.select_related.return_value = link_qs

            response = self.client.get(
                reverse("appointment-available-summary"),
                {
                    "date": now.date().isoformat(),
                    "clinic": str(clinic.clinic_id),
                    "specialty": "Dent",
                    "doctor": "Example",
                },
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["meta"]["clinics"][0]["id"], clinic.clinic_id)
        self.assertGreaterEqual(body["data"][0]["remainingCount"], 1)
        self.assertIn("Surgery", [spec["name"] for spec in body["data"][0]["specialties"]])

    def test_list_clinics_returns_serialized_data(self):
        clinics = [SimpleNamespace(clinic_id=1, name="Central Clinic", address="123 St", phone="555", opening_hours="9-5")]
        with patch("appointments.views.ClinicMA.objects") as mock_manager:
            mock_qs = MagicMock()
            mock_qs.order_by.return_value = clinics
            mock_manager.all.return_value = mock_qs
            response = self.client.get("/api/clinics")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["data"][0]["name"], "Central Clinic")
