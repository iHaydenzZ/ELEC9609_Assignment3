# config/wsgi.py
import os
from django.core.wsgi import get_wsgi_application

# 由于 settings/__init__.py 已经默认导入 dev，这里直接使用了
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()
