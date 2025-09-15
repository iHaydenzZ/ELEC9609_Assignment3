# accounts/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path("ping", views.ping, name="ping"),
    path("auth/register", views.register, name="register"),
    path("auth/login", views.login, name="login"),
    path("auth/logout", views.logout, name="logout"),
    path("auth/me", views.me, name="me"),
]
