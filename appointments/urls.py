# appointments/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("appointments", views.create_appointment, name="appointment-create"),
    path("appointments/my", views.list_my_appointments, name="appointment-my"),
    path("appointments/doctor-schedule", views.doctor_schedule, name="appointment-doctor-schedule"),
    path("appointments/available-summary", views.available_summary, name="appointment-available-summary"),
    path("appointments/doctor-available-slots", views.doctor_available_slots, name="appointment-doctor-available-slots"),
]
