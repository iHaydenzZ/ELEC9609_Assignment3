# dashboard/views.py
from django.shortcuts import render
from common.auth import require_auth

# --- DEBUG endpoints for A's infrastructure tests ---
from django.http import JsonResponse
from common.auth import require_auth, require_patient, require_doctor
from common.http import get_int, paginate_qs
from django.contrib.auth import get_user_model

@require_auth
def index(request):
    """Entry: route to different dashboard by role."""
    role = getattr(request.user, "role", None)
    if role == "DOCTOR":
        return render(request, "dash_doctor.html")
    # default: patient view
    return render(request, "dash_patient.html")

# --- DEBUG endpoints for A's infrastructure tests ---
@require_auth
def debug_auth_only(request):
    return JsonResponse({"ok": True, "who": request.user.username})

@require_patient
def debug_patient_only(request):
    return JsonResponse({"ok": True, "role": "PATIENT"})

@require_doctor
def debug_doctor_only(request):
    return JsonResponse({"ok": True, "role": "DOCTOR"})

@require_auth
def debug_users(request):
    """Use pagination helpers on User list."""
    page = get_int(request, "page", 1, 1)
    page_size = get_int(request, "page_size", 10, 1, 100)
    User = get_user_model()
    qs = User.objects.order_by("id")
    items, meta = paginate_qs(qs, page, page_size)
    data = [{"id": u.id, "username": u.username, "role": getattr(u, "role", None)} for u in items]
    return JsonResponse({"ok": True, "data": data, "meta": meta})

