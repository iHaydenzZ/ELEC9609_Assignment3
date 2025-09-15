# accounts/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("ping", views.ping, name="ping"),
    path("auth/login", views.login_placeholder, name="login"),
    path("auth/register", views.register_placeholder, name="register"),
]
