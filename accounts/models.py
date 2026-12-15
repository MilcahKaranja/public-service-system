"""
User accounts.

* ``User`` is the single custom user model (email is the login identifier).
* ``Citizen`` and ``Administrator`` are *proxy* subclasses of ``User``: they
  share the same table but have their own manager and override ``save`` so the
  role is always correct (inheritance + method overriding).
* Role-specific behaviour (dashboard, complaint visibility) is delegated to a
  role policy object from ``accounts.roles`` (polymorphism).
"""

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


class Role(models.TextChoices):
    CITIZEN = "CITIZEN", "Citizen"
    ADMINISTRATOR = "ADMINISTRATOR", "Administrator"


class UserManager(BaseUserManager):
    """Creates users with a hashed password; email is normalised to lower case."""

    use_in_migrations = True

    def _create_user(self, email, full_name, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        if not full_name:
            raise ValueError("A full name is required.")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, full_name=full_name.strip(), **extra_fields)
        user.set_password(password)  # stores a salted PBKDF2 hash, never the raw password
        user.save(using=self._db)
        return user

    def create_user(self, email, full_name, password=None, **extra_fields):
        extra_fields.setdefault("role", Role.CITIZEN)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, full_name, password, **extra_fields)

    def create_administrator(self, email, full_name, password=None, **extra_fields):
        extra_fields["role"] = Role.ADMINISTRATOR
        extra_fields.setdefault("is_staff", True)
        return self._create_user(email, full_name, password, **extra_fields)

    def create_superuser(self, email, full_name, password=None, **extra_fields):
        extra_fields.setdefault("is_superuser", True)
        extra_fields["is_staff"] = True
        return self.create_administrator(email, full_name, password, **extra_fields)

    def get_by_natural_key(self, username):
        return self.get(**{f"{self.model.USERNAME_FIELD}__iexact": username})


phone_validator = RegexValidator(
    regex=r"^\+?[0-9 ]{7,20}$", message="Enter a valid phone number (digits, spaces and an optional leading +)."
)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("email address", unique=True)
    full_name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=20, blank=True, validators=[phone_validator])
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CITIZEN, db_index=True)
    is_active = models.BooleanField("account active", default=True)
    is_staff = models.BooleanField("Django admin access", default=False)
    date_joined = models.DateTimeField("registration date", default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        ordering = ["full_name"]
        verbose_name = "user"
        verbose_name_plural = "users"

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}>"

    def save(self, *args, **kwargs):
        self.email = (self.email or "").strip().lower()
        super().save(*args, **kwargs)

    # --- Role helpers --------------------------------------------------------
    @property
    def is_citizen(self) -> bool:
        return self.role == Role.CITIZEN

    @property
    def is_administrator(self) -> bool:
        return self.role == Role.ADMINISTRATOR

    @property
    def policy(self):
        """The role policy object that implements this user's role-specific behaviour."""
        from accounts.roles import get_policy

        return get_policy(self)

    def get_dashboard_url(self) -> str:
        return self.policy.dashboard_url()

    def can_view_complaint(self, complaint) -> bool:
        return self.is_active and self.policy.can_view_complaint(self, complaint)

    def visible_complaints(self):
        return self.policy.visible_complaints(self)

    # --- Display helpers -----------------------------------------------------
    def get_full_name(self) -> str:
        return self.full_name

    def get_short_name(self) -> str:
        return self.full_name.split(" ")[0] if self.full_name else self.email

    @property
    def initials(self) -> str:
        parts = [p for p in self.full_name.split() if p]
        return "".join(p[0] for p in parts[:2]).upper() or self.email[:1].upper()

    @property
    def account_status(self) -> str:
        return "Active" if self.is_active else "Deactivated"


class CitizenManager(UserManager):
    def get_queryset(self):
        return super().get_queryset().filter(role=Role.CITIZEN)


class AdministratorManager(UserManager):
    def get_queryset(self):
        return super().get_queryset().filter(role=Role.ADMINISTRATOR)


class Citizen(User):
    """A member of the public who submits complaints."""

    objects = CitizenManager()

    class Meta:
        proxy = True
        verbose_name = "citizen"
        verbose_name_plural = "citizens"

    def save(self, *args, **kwargs):
        self.role = Role.CITIZEN
        self.is_staff = False
        self.is_superuser = False
        super().save(*args, **kwargs)

    @property
    def complaint_summary(self) -> dict:
        from complaints.models import Status

        counts = {s.value: 0 for s in Status}
        for row in self.complaints.values("status").annotate(n=models.Count("id")):
            counts[row["status"]] = row["n"]
        counts["TOTAL"] = sum(counts.values())
        return counts


class Administrator(User):
    """A staff member who reviews, assigns and resolves complaints."""

    objects = AdministratorManager()

    class Meta:
        proxy = True
        verbose_name = "administrator"
        verbose_name_plural = "administrators"

    def save(self, *args, **kwargs):
        self.role = Role.ADMINISTRATOR
        self.is_staff = True
        super().save(*args, **kwargs)
