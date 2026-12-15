"""Authentication, registration, roles and password security."""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.test import override_settings
from django.urls import reverse

from accounts.models import Citizen, Role
from accounts.services import AccountService
from core.exceptions import DuplicateAccountError, ServiceError

from .conftest import PASSWORD

User = get_user_model()

REG_DATA = {
    "full_name": "Wanjiku Mwangi",
    "email": "Wanjiku@Example.org",
    "phone_number": "+254 700 000 000",
    "password1": PASSWORD,
    "password2": PASSWORD,
}


@pytest.mark.django_db
class TestRegistration:
    def test_register_page_renders(self, client):
        response = client.get(reverse("accounts:register"))
        assert response.status_code == 200
        assert b"Create your account" in response.content

    def test_citizen_registration_creates_citizen_and_logs_in(self, client):
        response = client.post(reverse("accounts:register"), REG_DATA)
        assert response.status_code == 302
        assert response.url == reverse("complaints:citizen_dashboard")
        user = User.objects.get(email="wanjiku@example.org")  # email normalised to lower case
        assert user.role == Role.CITIZEN
        assert not user.is_staff and not user.is_superuser
        assert client.get(reverse("complaints:citizen_dashboard")).status_code == 200

    def test_registration_cannot_create_administrator(self, client):
        data = {**REG_DATA, "role": "ADMINISTRATOR", "is_staff": "on", "is_superuser": "on"}
        client.post(reverse("accounts:register"), data)
        user = User.objects.get(email="wanjiku@example.org")
        assert user.role == Role.CITIZEN
        assert not user.is_staff and not user.is_superuser

    def test_duplicate_email_rejected_case_insensitive(self, client, citizen):
        data = {**REG_DATA, "email": citizen.email.upper()}
        response = client.post(reverse("accounts:register"), data)
        assert response.status_code == 200
        assert b"already exists" in response.content
        assert User.objects.filter(email__iexact=citizen.email).count() == 1

    def test_duplicate_account_service_raises(self, citizen):
        with pytest.raises(DuplicateAccountError):
            AccountService().register_citizen(email=citizen.email, full_name="X Y", password=PASSWORD)

    def test_password_mismatch_and_weak_password(self, client):
        r = client.post(reverse("accounts:register"), {**REG_DATA, "password2": "different-Pass1"})
        assert b"do not match" in r.content
        r = client.post(reverse("accounts:register"), {**REG_DATA, "password1": "12345678", "password2": "12345678"})
        assert r.status_code == 200
        assert not User.objects.filter(email="wanjiku@example.org").exists()

    def test_required_fields(self, client):
        response = client.post(reverse("accounts:register"), {})
        assert response.status_code == 200
        assert response.context["form"].errors.keys() >= {"full_name", "email", "password1", "password2"}


@pytest.mark.django_db
class TestLoginLogout:
    def test_login_with_valid_credentials(self, client, citizen):
        response = client.post(reverse("accounts:login"), {"username": citizen.email, "password": PASSWORD})
        assert response.status_code == 302
        assert response.url == reverse("complaints:citizen_dashboard")

    def test_login_email_case_insensitive(self, client, citizen):
        response = client.post(reverse("accounts:login"), {"username": citizen.email.upper(), "password": PASSWORD})
        assert response.status_code == 302

    def test_admin_login_redirects_to_admin_dashboard(self, client, admin_user):
        response = client.post(reverse("accounts:login"), {"username": admin_user.email, "password": PASSWORD})
        assert response.url == reverse("complaints:admin_dashboard")

    def test_invalid_login(self, client, citizen):
        response = client.post(reverse("accounts:login"), {"username": citizen.email, "password": "wrong-password"})
        assert response.status_code == 200
        assert b"Invalid email or password" in response.content
        assert "_auth_user_id" not in client.session

    def test_inactive_user_cannot_login(self, client, citizen):
        citizen.is_active = False
        citizen.save()
        response = client.post(reverse("accounts:login"), {"username": citizen.email, "password": PASSWORD})
        assert response.status_code == 200
        assert "_auth_user_id" not in client.session

    def test_logout_requires_post(self, citizen_client):
        assert citizen_client.get(reverse("accounts:logout")).status_code == 405
        response = citizen_client.post(reverse("accounts:logout"))
        assert response.status_code == 302
        assert "_auth_user_id" not in citizen_client.session


@pytest.mark.django_db
class TestPasswordSecurity:
    @override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.PBKDF2PasswordHasher"])
    def test_password_is_hashed_with_pbkdf2(self):
        user = Citizen.objects.create_user(email="hash@example.org", full_name="Hash Test", password=PASSWORD)
        user.refresh_from_db()
        assert user.password != PASSWORD
        assert user.password.startswith("pbkdf2_sha256$")
        assert check_password(PASSWORD, user.password)

    def test_password_hash_not_exposed_on_pages(self, citizen_client, citizen):
        for url in [reverse("accounts:profile"), reverse("complaints:citizen_dashboard")]:
            assert citizen.password.encode() not in citizen_client.get(url).content

    def test_change_password(self, citizen_client, citizen):
        response = citizen_client.post(
            reverse("accounts:password_change"),
            {"old_password": PASSWORD, "new_password1": "An0ther-Secret!", "new_password2": "An0ther-Secret!"},
        )
        assert response.status_code == 302
        citizen.refresh_from_db()
        assert citizen.check_password("An0ther-Secret!")
        # session kept valid after password change
        assert citizen_client.get(reverse("accounts:profile")).status_code == 200

    def test_profile_update_cannot_change_role(self, citizen_client, citizen):
        citizen_client.post(
            reverse("accounts:profile"),
            {"full_name": "Jane Updated", "email": citizen.email, "phone_number": "0711222333", "role": "ADMINISTRATOR"},
        )
        citizen.refresh_from_db()
        assert citizen.full_name == "Jane Updated"
        assert citizen.role == Role.CITIZEN


@pytest.mark.django_db
class TestRoleAccess:
    ADMIN_URLS = [
        "complaints:admin_dashboard",
        "complaints:manage_list",
        "complaints:category_list",
        "departments:list",
        "departments:create",
        "accounts:citizen_list",
        "reports:index",
        "reports:print",
        "reports:export",
    ]

    @pytest.mark.parametrize("name", ADMIN_URLS)
    def test_citizen_forbidden_from_admin_pages(self, citizen_client, name):
        assert citizen_client.get(reverse(name)).status_code == 403

    @pytest.mark.parametrize("name", ADMIN_URLS)
    def test_admin_can_open_admin_pages(self, admin_client, categories, name):
        assert admin_client.get(reverse(name)).status_code == 200

    @pytest.mark.parametrize("name", ADMIN_URLS + ["complaints:citizen_dashboard", "complaints:create", "accounts:profile"])
    def test_anonymous_redirected_to_login(self, client, name):
        response = client.get(reverse(name))
        assert response.status_code == 302
        assert reverse("accounts:login") in response.url

    def test_admin_cannot_use_citizen_pages(self, admin_client):
        assert admin_client.get(reverse("complaints:create")).status_code == 403

    def test_dashboard_redirect_is_role_based(self, citizen_client, admin_client):
        assert citizen_client.get(reverse("core:dashboard")).url == reverse("complaints:citizen_dashboard")
        assert admin_client.get(reverse("core:dashboard")).url == reverse("complaints:admin_dashboard")

    def test_admin_can_deactivate_citizen(self, admin_client, citizen):
        admin_client.post(reverse("accounts:citizen_toggle", args=[citizen.pk]))
        citizen.refresh_from_db()
        assert not citizen.is_active

    def test_admin_cannot_deactivate_self(self, admin_user):
        with pytest.raises(ServiceError):
            AccountService.set_account_status(admin_user, active=False, acting_user=admin_user)

    def test_citizen_list_shows_citizens_only(self, admin_client, citizen, admin_user):
        content = admin_client.get(reverse("accounts:citizen_list")).content
        assert citizen.email.encode() in content
        assert admin_user.email.encode() not in content.split(b"<main")[1]


@pytest.mark.django_db
def test_create_admin_command(monkeypatch):
    from django.core.management import call_command

    monkeypatch.setenv("PSR_ADMIN_PASSWORD", "Very-Secure-Admin-1")
    call_command("create_admin", "--email", "boss@example.org", "--name", "Boss", "--no-input")
    user = User.objects.get(email="boss@example.org")
    assert user.is_administrator and user.is_superuser and user.check_password("Very-Secure-Admin-1")


@pytest.mark.django_db
def test_create_admin_command_rejects_weak_password(monkeypatch):
    from django.core.management import call_command
    from django.core.management.base import CommandError

    monkeypatch.setenv("PSR_ADMIN_PASSWORD", "123")
    with pytest.raises(CommandError):
        call_command("create_admin", "--email", "weak@example.org", "--no-input")
