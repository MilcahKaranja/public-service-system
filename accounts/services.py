"""Account business logic, kept out of the views."""

from django.db import IntegrityError, transaction

from core.exceptions import DuplicateAccountError, ServiceError

from .models import Citizen, User


class AccountService:
    """Registers citizens and changes account status."""

    def __init__(self, notifier=None):
        from core.notifications import default_notifier

        self._notifier = notifier or default_notifier()

    @staticmethod
    def email_in_use(email: str, exclude_pk=None) -> bool:
        qs = User.objects.filter(email__iexact=(email or "").strip())
        if exclude_pk is not None:
            qs = qs.exclude(pk=exclude_pk)
        return qs.exists()

    def register_citizen(self, *, email: str, full_name: str, password: str, phone_number: str = "") -> Citizen:
        """
        Create a citizen account. The role is fixed by the ``Citizen`` proxy, so
        a registration request can never create an administrator.
        """
        if self.email_in_use(email):
            raise DuplicateAccountError()
        try:
            with transaction.atomic():
                citizen = Citizen.objects.create_user(
                    email=email, full_name=full_name, password=password, phone_number=phone_number.strip()
                )
        except IntegrityError as exc:  # race between the check above and the insert
            raise DuplicateAccountError() from exc
        self._notifier.send(citizen, f"Welcome, {citizen.get_short_name()}! Your citizen account is ready.")
        return citizen

    @staticmethod
    def set_account_status(target: User, *, active: bool, acting_user: User) -> User:
        if not acting_user.is_administrator:
            raise ServiceError("Only administrators can change account status.")
        if target.pk == acting_user.pk and not active:
            raise ServiceError("You cannot deactivate your own account.")
        if not target.is_citizen:
            raise ServiceError("Only citizen accounts can be managed here.")
        target.is_active = active
        target.save(update_fields=["is_active", "updated_at"])
        return target
