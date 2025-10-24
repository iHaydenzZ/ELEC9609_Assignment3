from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from accounts.forms import (
    CustomAuthenticationForm,
    CustomUserCreationForm,
    EmailOTPForm,
    MFAEnableForm,
    MFAVerifyForm,
)
from accounts.models import MFASecret, OTPCode


class CustomUserCreationFormTests(TestCase):
    def setUp(self):
        self.User = get_user_model()

    def test_save_populates_username_and_defaults_role(self):
        form = CustomUserCreationForm(
            data={
                "email": "new_user@example.com",
                "first_name": "New User",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()

        self.assertEqual(user.username, "new_user@example.com")
        self.assertEqual(user.email, "new_user@example.com")
        self.assertEqual(user.first_name, "New User")
        self.assertEqual(user.role, self.User.Roles.PATIENT)

    def test_clean_email_rejects_duplicates(self):
        self.User.objects.create_user(
            username="dup@example.com",
            email="dup@example.com",
            password="StrongPass123!",
        )

        form = CustomUserCreationForm(
            data={
                "email": "dup@example.com",
                "first_name": "Someone",
                "password1": "AnotherPass123!",
                "password2": "AnotherPass123!",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)


class MFAFormsTests(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.create_user(
            username="mfa@example.com",
            email="mfa@example.com",
            password="StrongPass123!",
        )

    def test_mfa_enable_form_validates_token_via_secret(self):
        secret = MFASecret.objects.create(user=self.user, secret_key="A" * 32)
        with patch("accounts.models.MFASecret.verify_token", return_value=True) as mock_verify:
            form = MFAEnableForm(self.user, data={"token": "123456"})
            self.assertTrue(form.is_valid(), form.errors)
            mock_verify.assert_called_once_with("123456")

    def test_mfa_enable_form_requires_existing_secret(self):
        form = MFAEnableForm(self.user, data={"token": "654321"})
        self.assertFalse(form.is_valid())
        self.assertIn("MFA not set up", form.errors["token"][0])

    def test_mfa_verify_form_checks_token(self):
        secret = MFASecret.objects.create(user=self.user, secret_key="B" * 32, is_enabled=True)
        with patch("accounts.models.MFASecret.verify_token", return_value=True):
            form = MFAVerifyForm(self.user, data={"token": "112233"})
            self.assertTrue(form.is_valid(), form.errors)

    def test_mfa_verify_form_handles_missing_secret(self):
        form = MFAVerifyForm(self.user, data={"token": "001122"})
        self.assertFalse(form.is_valid())
        self.assertIn("MFA not configured", form.errors["token"][0])


class EmailOTPFormTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="otp@example.com",
            email="otp@example.com",
            password="StrongPass123!",
        )

    def test_email_otp_form_marks_code_used(self):
        otp = OTPCode.objects.create(user=self.user)
        form = EmailOTPForm(self.user, data={"otp_code": otp.code})
        self.assertTrue(form.is_valid(), form.errors)

        otp.refresh_from_db()
        self.assertTrue(otp.is_used)

    def test_email_otp_form_rejects_expired_code(self):
        otp = OTPCode.objects.create(user=self.user)
        otp.expires_at = timezone.now() - timedelta(minutes=1)
        otp.save(update_fields=["expires_at"])

        form = EmailOTPForm(self.user, data={"otp_code": otp.code})
        self.assertFalse(form.is_valid())
        self.assertIn("Invalid or expired", form.errors["otp_code"][0])


class CustomAuthenticationFormTests(TestCase):
    def test_username_field_label_is_email(self):
        form = CustomAuthenticationForm(request=None, data=None)
        username_field = form.fields["username"]
        password_field = form.fields["password"]
        self.assertEqual(username_field.label, "Email")
        self.assertEqual(username_field.widget.attrs.get("placeholder"), "Email address")
        self.assertEqual(password_field.widget.attrs.get("placeholder"), "Password")
