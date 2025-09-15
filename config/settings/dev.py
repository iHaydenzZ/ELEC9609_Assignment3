# config/settings/dev.py
from .base import *
import os

DEBUG = True

# Email goes to console in dev
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Optionally load DB_URL from env to use Postgres/MySQL in dev if desired
DB_URL = os.getenv("DB_URL")
if DB_URL:
    # if you need, you can insert dj-database-url here (e.g. for mySQL or Postgres); keeping minimal for now
    pass
