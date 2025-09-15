# appointments/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("appointments", views.create_appointment, name="appointment-create"),
    path("appointments/my", views.list_my_appointments, name="appointment-my"),
]
