"""WSGI entry point. Gunicorn runs this on the Elastic Beanstalk servers (see Procfile)."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ptb.settings")

application = get_wsgi_application()
