# clinics/views.py
from django.views.decorators.http import require_GET
from common.responses import ok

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
