"""
App configuration for the complaints app.

ready() imports the state classes so each one registers itself in
ComplaintState's registry (see complaints/states.py).
"""

from django.apps import AppConfig


class ComplaintsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "complaints"

    def ready(self):
        # Import the state classes so they register themselves.
        from . import states  # noqa: F401
