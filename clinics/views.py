# clinics/views.py
from django.views.decorators.http import require_GET
from .models import SpecialtyMA
from common.responses import ok, err
import json
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import URLError, HTTPError

@require_GET
def list_dentists(request):
    # Return empty list with pagination meta to keep contract stable
    page = int(request.GET.get("page", 1))
    page_size = int(request.GET.get("page_size", 10))
    return ok(data=[], meta={"page": page, "page_size": page_size, "total": 0})

@require_GET
def get_dentist(request, dentist_id: int):
    # Placeholder shape for front-end contract
    data = {
        "id": dentist_id,
        "name": None,
        "clinic": None,
        "avg_rating": None,
        "languages": [],
        "specialties": [],
        "bio": None,
    }
    return ok(data)

@require_GET
def get_slots(request, dentist_id: int):
    # date=YYYY-MM-DD expected; now returns empty list (to be implemented later)
    return ok([])

@require_GET
def list_specialties(request):
    specialties = SpecialtyMA.objects.all().order_by('name')
    data = [{
        "id": specialty.id,
        "name": specialty.name,
        "description": specialty.description,
        "fee": specialty.fee,
    } for specialty in specialties]
    return ok(data=data, meta={"count": len(data)})


# === ADD: simple Sydney weather endpoint ===
def sydney_weather(request):
    """
    GET /api/clinics/weather/sydney
    Use Open-Meteo to get the current weather in Sydney (no API Key required)
    Returns: { temperature, windspeed, time }
    """
    try:
        base_url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": -33.87,   # Sydney
            "longitude": 151.21,
            "current_weather": True,
        }
        url = f"{base_url}?{urlencode(params)}"
        with urlopen(url, timeout=5) as resp:
            payload = json.load(resp)
        data = (payload or {}).get("current_weather", {}) or {}
        return ok({
            "temperature": data.get("temperature"),
            "windspeed": data.get("windspeed"),
            "time": data.get("time"),
        })
    except (HTTPError, URLError, ValueError, Exception) as e:
        return err("WEATHER_ERROR", f"Failed to fetch weather: {e}", status=500)

