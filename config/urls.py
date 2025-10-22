# config/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # keep admin for dev convenience (not used as user-facing admin panel)
    path("admin/", admin.site.urls),

    # project modules
    path("api/", include("accounts.urls")),
    path("api/", include("clinics.urls")),
    path("api/", include("appointments.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("api/clinics/", include("clinics.urls")), 
]

# static & media for dev
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
