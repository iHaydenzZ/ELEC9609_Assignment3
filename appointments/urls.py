# appointments/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("admin/appointments", views.admin_appointment_list, name="admin-appointment-list"),
    path("admin/appointments/<int:appointment_id>", views.admin_appointment_detail, name="admin-appointment-detail"),
    path("appointments", views.create_appointment, name="appointment-create"),
    path("appointments/<int:appointment_id>/cancel", views.cancel_appointment, name="appointment-cancel"),
    path("appointments/my", views.list_my_appointments, name="appointment-my"),
    path("appointments/doctor-schedule", views.doctor_schedule, name="appointment-doctor-schedule"),
    path("appointments/available-summary", views.available_summary, name="appointment-available-summary"),
    path("appointments/doctor-available-slots", views.doctor_available_slots, name="appointment-doctor-available-slots"),
    path("availability", views.create_availability, name="availability-create"),
    path("clinics", views.list_clinics, name="clinics-list"),
]
