import json

from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import MFASecret


User = get_user_model()


class AuthAPITests(TestCase):
    def setUp(self):
        self.password = "UltraSecure123!"
        self.user = User.objects.create_user(
            username="existing@example.com",
            email="existing@example.com",
            password=self.password,
            first_name="Existing",
        )

    def test_register_creates_user_and_returns_payload(self):
        payload = {
            "name": "Alice Example",
            "email": "alice@example.com",
            "password": "ValidPass1234!",
        }
        response = self.client.post(
            "/api/auth/register",
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["data"]["email"], payload["email"])

        created = User.objects.get(email=payload["email"])
        self.assertEqual(created.username, payload["email"])
        self.assertNotEqual(created.password, payload["password"])

    def test_register_rejects_duplicate_email(self):
        payload = {
            "name": "Duplicate",
            "email": self.user.email,
            "password": "ValidPass1234!",
        }
        response = self.client.post(
            "/api/auth/register",
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 409)
        body = response.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "CONFLICT")

    def test_register_rejects_weak_password(self):
        payload = {
            "name": "Weak",
            "email": "weak@example.com",
            "password": "short",
        }
        response = self.client.post(
            "/api/auth/register",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        body = response.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "VALIDATION_ERROR")

    def test_login_returns_user_and_sets_session(self):
        response = self.client.post(
            "/api/auth/login",
            data=json.dumps({"email": self.user.email, "password": self.password}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["data"]["email"], self.user.email)

        me = self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, 200)
        self.assertTrue(me.json()["ok"])

    def test_login_requires_mfa_when_enabled(self):
        MFASecret.objects.create(user=self.user, secret_key="A" * 32, is_enabled=True)
        response = self.client.post(
            "/api/auth/login",
            data=json.dumps({"email": self.user.email, "password": self.password}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertTrue(body["data"]["mfaRequired"])
        self.assertIn("pending_user_id", self.client.session)

    def test_login_with_invalid_credentials_returns_error(self):
        response = self.client.post(
            "/api/auth/login",
            data=json.dumps({"email": self.user.email, "password": "bad-pass"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        body = response.json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "VALIDATION_ERROR")

    def test_me_requires_authentication(self):
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.json()["ok"])

    def test_logout_clears_session(self):
        self.client.force_login(self.user)

        response = self.client.post("/api/auth/logout")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])

        after = self.client.get("/api/auth/me")
        self.assertEqual(after.status_code, 401)
        self.assertFalse(after.json()["ok"])
