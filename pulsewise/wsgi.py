"""
WSGI config for pulsewise project.

It exposes the WSGI callable as a module-level variable named ``application``.
Vercel finds this file through WSGI_APPLICATION in settings.py.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pulsewise.settings')

application = get_wsgi_application()

# On Vercel we can't run "python manage.py migrate" in a terminal,
# so the server creates/updates the database tables itself when it starts.
# If the tables already exist, this does nothing.
# Only when a database is connected, so the site still opens before that.
if "VERCEL" in os.environ and (os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")):
    from django.core.management import call_command

    call_command("migrate", interactive=False, verbosity=0)
