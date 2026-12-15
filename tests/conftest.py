"""Shared pytest fixtures."""

import pytest
from django.test import Client

from accounts.models import Administrator, Citizen
from complaints.models import Category
from complaints.services import ComplaintSubmissionService, ComplaintWorkflowService
from core.notifications import CompositeNotifier, InAppNotifier
from departments.models import Department

PASSWORD = "Str0ng-Pass!2026"


@pytest.fixture(autouse=True)
def _fast_hashing(settings):
    """Use a fast password hasher so the suite runs quickly (real hasher tested separately)."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def departments(db):
    names = [
        "Roads and Infrastructure",
        "Sanitation Department",
        "Water Services",
        "Electricity and Public Lighting",
        "General Public Services",
    ]
    return {n: Department.objects.create(name=n, description=f"{n} description") for n in names}


@pytest.fixture
def categories(departments):
    spec = [
        ("Roads", "roads", "cone-striped", "Roads and Infrastructure"),
        ("Sanitation", "sanitation", "trash3", "Sanitation Department"),
        ("Water", "water", "droplet-half", "Water Services"),
        ("Electricity", "electricity", "lightbulb", "Electricity and Public Lighting"),
        ("Other Public Services", "other", "building", "General Public Services"),
    ]
    return {
        code: Category.objects.create(name=name, code=code, icon=icon, default_department=departments[dept])
        for name, code, icon, dept in spec
    }


@pytest.fixture
def citizen(db):
    return Citizen.objects.create_user(email="jane@example.org", full_name="Jane Citizen", password=PASSWORD)


@pytest.fixture
def other_citizen(db):
    return Citizen.objects.create_user(email="john@example.org", full_name="John Other", password=PASSWORD)


@pytest.fixture
def admin_user(db):
    return Administrator.objects.create_superuser(email="admin@example.org", full_name="Ada Admin", password=PASSWORD)


@pytest.fixture
def citizen_client(citizen):
    c = Client()
    c.force_login(citizen)
    return c


@pytest.fixture
def other_client(other_citizen):
    c = Client()
    c.force_login(other_citizen)
    return c


@pytest.fixture
def admin_client(admin_user):
    c = Client()
    c.force_login(admin_user)
    return c


@pytest.fixture
def notifier():
    return CompositeNotifier([InAppNotifier()])


@pytest.fixture
def submit(categories, notifier):
    """Factory: submit(citizen, category_code='roads', **overrides) -> Complaint."""

    service = ComplaintSubmissionService(notifier)

    def _submit(user, code="roads", **overrides):
        data = {
            "title": "Pothole on Main Street",
            "description": "A deep pothole is damaging vehicles near the market.",
            "category": categories[code],
            "location": "Main Street, near the market",
        }
        data.update(overrides)
        return service.submit(user, data)

    return _submit


@pytest.fixture
def workflow(notifier):
    return ComplaintWorkflowService(notifier)
