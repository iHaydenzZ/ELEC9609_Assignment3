# config/settings/dev.py
from .base import *
import os

DEBUG = True

# Email goes to console in dev
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Force medical_appointment schema in dev via connection options
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME", "clinic_management"),
        "USER": os.getenv("DB_USER", "postgres"),
        "PASSWORD": os.getenv("DB_PASSWORD", "postgres"),
        "HOST": os.getenv("DB_HOST", "localhost"),
        "PORT": os.getenv("DB_PORT", "5432"),
        "OPTIONS": {"options": "-c search_path=medical_appointment"},
        "DISABLE_SERVER_SIDE_CURSORS": True,
    }
}

