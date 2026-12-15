"""
Safely create (or promote) an administrator account.

Usage:
    python manage.py create_admin --email admin@example.org --name "Jane Admin"

The password is never hard-coded: it is read from the PSR_ADMIN_PASSWORD
environment variable when --no-input is given, otherwise it is prompted for
twice without being echoed.
"""

import getpass
import os

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from accounts.models import Role, User


class Command(BaseCommand):
    help = "Create an administrator account (password from prompt or PSR_ADMIN_PASSWORD)."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--name", default="System Administrator")
        parser.add_argument("--no-input", action="store_true", help="Read the password from PSR_ADMIN_PASSWORD.")

    def _read_password(self, no_input: bool) -> str:
        if no_input:
            password = os.environ.get("PSR_ADMIN_PASSWORD", "")
            if not password:
                raise CommandError("Set the PSR_ADMIN_PASSWORD environment variable when using --no-input.")
            return password
        while True:
            first = getpass.getpass("Password: ")
            second = getpass.getpass("Password (again): ")
            if first != second:
                self.stderr.write("Passwords do not match. Try again.")
                continue
            return first

    def handle(self, *args, **options):
        email = options["email"].strip().lower()
        password = self._read_password(options["no_input"])
        probe = User(email=email, full_name=options["name"])
        try:
            password_validation.validate_password(password, probe)
        except ValidationError as error:
            raise CommandError("Weak password: " + " ".join(error.messages))

        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            User.objects.create_superuser(email=email, full_name=options["name"], password=password)
            self.stdout.write(self.style.SUCCESS(f"Administrator {email} created."))
        else:
            user.role = Role.ADMINISTRATOR
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True
            user.set_password(password)
            user.save()
            self.stdout.write(self.style.SUCCESS(f"Existing account {email} promoted to administrator."))
