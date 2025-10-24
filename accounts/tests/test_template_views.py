from types import SimpleNamespace
from unittest.mock import ANY, patch

from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import TestCase
from django.urls import reverse

from accounts.models import MFASecret, OTPCode


User = get_user_model()


class AccountTemplateViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="templ@example.com",
            email="templ@example.com",
            password="StrongPass123!",
            role=User.Roles.PATIENT,
        )

    def _redirect_stub(self, *_, **__):
        return HttpResponse(status=302)

    def test_mfa_setup_creates_secret_and_enables_on_post(self):
        self.client.force_login(self.user)

        # First load should create a secret
        with patch("accounts.views.render", return_value=HttpResponse()):
            response = self.client.get(reverse("mfa_setup"))
        self.assertEqual(response.status_code, 200)
        secret = MFASecret.objects.get(user=self.user)
        self.assertFalse(secret.is_enabled)

        with patch("accounts.models.MFASecret.verify_token", return_value=True), patch(
            "accounts.views.redirect", side_effect=self._redirect_stub
        ):
            response = self.client.post(reverse("mfa_setup"), {"token": "123456"})

        self.assertEqual(response.status_code, 302)
        secret.refresh_from_db()
        self.assertTrue(secret.is_enabled)

    def test_mfa_disable_removes_secret(self):
        secret = MFASecret.objects.create(user=self.user, secret_key="A" * 32, is_enabled=True)
        self.client.force_login(self.user)

        with patch("accounts.views.redirect", side_effect=self._redirect_stub):
            response = self.client.post(reverse("mfa_disable"))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(MFASecret.objects.filter(pk=secret.pk).exists())

    def test_mfa_verify_with_pending_user_logs_in(self):
        secret = MFASecret.objects.create(user=self.user, secret_key="B" * 32, is_enabled=True)
        session = self.client.session
        session["pending_user_id"] = self.user.id
        session.save()

        with patch("accounts.models.MFASecret.verify_token", return_value=True), patch(
            "accounts.views.auth_login"
        ) as mock_login, patch("accounts.views.redirect", side_effect=self._redirect_stub):
            response = self.client.post(reverse("mfa_verify"), {"token": "123456"})

        self.assertEqual(response.status_code, 302)
        mock_login.assert_called_once()
        secret.refresh_from_db()
        self.assertIsNotNone(secret.last_used)

    def test_send_email_otp_creates_code_and_redirects(self):
        with patch("accounts.views.redirect", side_effect=self._redirect_stub):
            response = self.client.post(reverse("send_email_otp"), {"email": self.user.email})

        self.assertEqual(response.status_code, 302)
        self.assertTrue(OTPCode.objects.filter(user=self.user).exists())

    def test_verify_email_otp_logs_in_on_success(self):
        otp = OTPCode.objects.create(user=self.user)
        with patch("accounts.views.auth_login") as mock_login, patch(
            "accounts.views.redirect", side_effect=self._redirect_stub
        ):
            response = self.client.post(
                reverse("verify_email_otp", args=[self.user.id]),
                {"otp_code": otp.code},
            )

        self.assertEqual(response.status_code, 302)
        mock_login.assert_called_once_with(ANY, self.user)
        otp.refresh_from_db()
        self.assertTrue(otp.is_used)

    def test_register_view_redirects_authenticated_user(self):
        self.client.force_login(self.user)
        with patch("accounts.views.redirect", side_effect=self._redirect_stub) as mock_redirect:
            response = self.client.get("/api/register/")
        self.assertEqual(response.status_code, 302)
        mock_redirect.assert_called_once()

    def test_register_view_renders_form_on_get(self):
        with patch("accounts.views.render", return_value=HttpResponse("ok")) as mock_render:
            response = self.client.get("/api/register/")
        self.assertEqual(response.status_code, 200)
        mock_render.assert_called_once()

    def test_register_view_successful_submission_logs_in(self):
        with patch("accounts.views.CustomUserCreationForm") as mock_form, patch(
            "accounts.views.messages"
        ) as mock_messages, patch("accounts.views.redirect", side_effect=self._redirect_stub), patch(
            "accounts.views.auth_login"
        ) as mock_login:
            instance = mock_form.return_value
            instance.is_valid.return_value = True
            instance.save.return_value = SimpleNamespace(email="new@example.com", first_name="New User")
            response = self.client.post("/api/register/", {"email": "new@example.com"})

        self.assertEqual(response.status_code, 302)
        mock_login.assert_called_once()
        self.assertTrue(mock_messages.success.called)

    def test_login_view_redirects_authenticated_user(self):
        self.client.force_login(self.user)
        with patch("accounts.views.redirect", side_effect=self._redirect_stub):
            response = self.client.get("/api/login/")
        self.assertEqual(response.status_code, 302)

    def test_login_view_invalid_form_renders_template(self):
        with patch("accounts.views.CustomAuthenticationForm") as mock_form, patch(
            "accounts.views.render", return_value=HttpResponse("ok")
        ) as mock_render:
            mock_form.return_value.is_valid.return_value = False
            response = self.client.post("/api/login/", {"email": "user@example.com"})

        self.assertEqual(response.status_code, 200)
        mock_render.assert_called_once()

    def test_login_view_with_mfa_enabled_redirects_to_verify(self):
        user = User.objects.create_user(
            username="mfadoctor@example.com",
            email="mfadoctor@example.com",
            password="StrongPass123!",
        )
        mfa_secret = MFASecret.objects.create(user=user, secret_key="C" * 32, is_enabled=True)
        with patch("accounts.views.CustomAuthenticationForm") as mock_form, patch(
            "accounts.views.redirect", side_effect=self._redirect_stub
        ) as mock_redirect, patch("accounts.views.messages"):
            mock_form.return_value.is_valid.return_value = True
            mock_form.return_value.get_user.return_value = user
            response = self.client.post("/api/login/", {"email": user.email})

        self.assertEqual(response.status_code, 302)
        self.assertIn("pending_user_id", self.client.session)
        mock_redirect.assert_called()

    def test_logout_view_logs_out_and_redirects(self):
        self.client.force_login(self.user)
        with patch("accounts.views.redirect", side_effect=self._redirect_stub), patch(
            "accounts.views.auth_logout"
        ) as mock_logout, patch("accounts.views.messages"):
            response = self.client.get("/api/logout/")

        self.assertEqual(response.status_code, 302)
        mock_logout.assert_called_once()

    def test_profile_view_renders_template(self):
        self.client.force_login(self.user)
        with patch("accounts.views.render", return_value=HttpResponse("ok")) as mock_render:
            response = self.client.get("/api/profile/")
        self.assertEqual(response.status_code, 200)
        mock_render.assert_called_once()
