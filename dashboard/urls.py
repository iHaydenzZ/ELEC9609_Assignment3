# dashboard/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # --- DEBUG endpoints for A's infrastructure tests ---
    path("debug/auth-only/", views.debug_auth_only, name="debug-auth-only"),
    path("debug/patient-only/", views.debug_patient_only, name="debug-patient-only"),
    path("debug/doctor-only/", views.debug_doctor_only, name="debug-doctor-only"),
    path("debug/users/", views.debug_users, name="debug-users"),

    path("", views.index, name="dashboard-index"),
]

