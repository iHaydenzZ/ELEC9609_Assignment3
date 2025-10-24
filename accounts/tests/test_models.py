from django.contrib.auth import get_user_model
from django.test import TestCase
from accounts.models import (
    DoctorMA,
    DoctorProfile,
    DoctorSpecialtyMA,
    MFASecret,
    OTPCode,
    PatientMA,
    PatientProfile,
)
from clinics.models import SpecialtyMA


User = get_user_model()


class AccountModelStrTests(TestCase):
    def test_patient_and_doctor_profile_str(self):
        patient_user = User.objects.create_user(
            username="patient.profile@example.com",
            email="patient.profile@example.com",
            password="StrongPass123!",
            first_name="Patient",
        )
        doctor_user = User.objects.create_user(
            username="doctor.profile@example.com",
            email="doctor.profile@example.com",
            password="StrongPass123!",
            first_name="Doctor",
        )
        patient = PatientProfile.objects.create(user=patient_user, full_name="Jane Doe")
        doctor_profile = DoctorProfile.objects.create(user=doctor_user, title="Dr", years_experience=5)
        self.assertIn("Patient: Jane Doe", str(patient))
        self.assertIn("Doctor:", str(doctor_profile))

    def test_mfa_secret_string_and_generation(self):
        user = User.objects.create_user(
            username="mfa-str@example.com",
            email="mfa-str@example.com",
            password="StrongPass123!",
        )
        secret = MFASecret.objects.create(user=user, secret_key="A" * 32)
        self.assertIn(user.email, str(secret))
        new_secret = secret.generate_secret()
        self.assertEqual(len(new_secret), 32)

    def test_otp_code_str_and_mark_used(self):
        user = User.objects.create_user(
            username="otp-str@example.com",
            email="otp-str@example.com",
            password="StrongPass123!",
        )
        otp = OTPCode.objects.create(user=user)
        self.assertIn(user.email, str(otp))
        self.assertTrue(otp.is_valid())
        otp.mark_used()
        otp.refresh_from_db()
        self.assertTrue(otp.is_used)

    def test_unmanaged_models_str(self):
        patient = PatientMA(id=1, name="Legacy Patient", email="pat@example.com", phone="123")
        doctor = DoctorMA(id=2, name="Legacy Doctor", email="doc@example.com", phone="555")
        specialty = SpecialtyMA(id=5, name="Orthodontics", description="Braces", fee=120.0)
        doctor_specialty = DoctorSpecialtyMA(doctor=doctor, specialty=specialty)
        self.assertIn("Legacy Patient", str(patient))
        self.assertIn("Legacy Doctor", str(doctor))
        self.assertIn("Orthodontics", str(doctor_specialty))
