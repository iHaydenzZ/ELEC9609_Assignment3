# accounts/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # API endpoints
    path("ping", views.ping, name="ping"),
    path("auth/register", views.register, name="register"),
    path("auth/login", views.login, name="login"),
    path("auth/logout", views.logout, name="logout"),
    path("auth/me", views.me, name="me"),
    path("admin/doctors", views.admin_doctor_list, name="admin-doctor-list"),
    path("admin/doctors/<int:doctor_id>", views.admin_doctor_detail, name="admin-doctor-detail"),
    path("admin/patients", views.admin_patient_list, name="admin-patient-list"),
    
    # Template-based views
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),
    
    # MFA views
    path("mfa/setup/", views.mfa_setup, name="mfa_setup"),
    path("mfa/disable/", views.mfa_disable, name="mfa_disable"),
    path("mfa/verify/", views.mfa_verify, name="mfa_verify"),
    path("mfa/email-otp/", views.send_email_otp, name="send_email_otp"),
    path("mfa/verify-email-otp/<int:user_id>/", views.verify_email_otp, name="verify_email_otp"),

    path("doctors/me", views.doctor_me, name="doctor-me"),
    path("admin/users", views.admin_user_list, name="admin-user-list"),
    path("admin/users/<int:user_id>", views.admin_user_detail, name="admin-user-detail"),
]
