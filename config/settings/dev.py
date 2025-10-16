# config/settings/dev.py
from .base import *
DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True
import os

DEBUG = True

# Email goes to console in dev
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# PostgreSQL database configuration for development
# Set these environment variables or use the defaults in base.py
DB_NAME='clinic_management'
DB_USER='postgres'
DB_PASSWORD='postgres'
DB_HOST='localhost'
DB_PORT=5432

