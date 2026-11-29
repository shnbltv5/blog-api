import os

from celery import Celery

from settings.conf import BLOG_ENV_ID

# the same way as manage.py, so the worker and runserver use the same settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"settings.env.{BLOG_ENV_ID}")

app = Celery("settings")
app.config_from_object("django.conf:settings", namespace="CELERY") # reads CELERY_* settings
app.autodiscover_tasks()  # finds tasks.py in every app of INSTALLED_APPS
