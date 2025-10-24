# clinics/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("dentists", views.list_dentists, name="dentist-list"),
    path("dentists/<int:dentist_id>", views.get_dentist, name="dentist-detail"),
    path("dentists/<int:dentist_id>/slots", views.get_slots, name="dentist-slots"),
    path("specialties", views.list_specialties, name="specialty-list"),
    path("weather/sydney", views.sydney_weather, name="weather-sydney"), 
]
