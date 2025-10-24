from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import TestCase
from django.urls import reverse

from clinics.models import ClinicMA


class ClinicViewsTests(TestCase):
    def test_list_dentists_returns_pagination_meta(self):
        response = self.client.get(reverse("dentist-list"), {"page": "2", "page_size": "5"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["meta"]["page"], 2)
        self.assertEqual(payload["meta"]["page_size"], 5)

    def test_list_specialties_serializes_queryset(self):
        specialty = SimpleNamespace(id=1, name="Orthodontics", description="Braces", fee=150.0)
        with patch("clinics.views.SpecialtyMA.objects") as mock_manager:
            mock_qs = MagicMock()
            mock_qs.order_by.return_value = [specialty]
            mock_manager.all.return_value = mock_qs
            response = self.client.get(reverse("specialty-list"))

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["name"], "Orthodontics")

    def test_get_dentist_returns_placeholder_payload(self):
        response = self.client.get(reverse("dentist-detail", args=[42]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["id"], 42)

    def test_get_slots_returns_empty_list(self):
        response = self.client.get(reverse("dentist-slots", args=[101]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"], [])

    @patch("clinics.views.requests.get")
    def test_sydney_weather_returns_current_weather(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"current_weather": {"temperature": 21.5, "windspeed": 10, "time": "2024-05-01T10:00"}}
        mock_get.return_value = mock_resp

        response = self.client.get(reverse("weather-sydney"))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["data"]["temperature"], 21.5)
        mock_get.assert_called_once()

    @patch("clinics.views.requests.get", side_effect=Exception("boom"))
    def test_sydney_weather_handles_errors(self, mock_get):
        response = self.client.get(reverse("weather-sydney"))
        self.assertEqual(response.status_code, 500)
        body = response.json()
        self.assertEqual(body["error"]["code"], "WEATHER_ERROR")
        mock_get.assert_called_once()

    def test_clinic_model_str_returns_name(self):
        clinic = ClinicMA(clinic_id=1, name="Central Clinic", address="123 St", phone="555")
        self.assertEqual(str(clinic), "Central Clinic")
