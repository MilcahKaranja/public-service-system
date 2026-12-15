"""
Shared, reusable model building blocks.

The abstract base classes below are *inherited* by concrete models in the
other applications (Department, Category, Complaint, Notification...). They are
abstract, so Django creates no table for them: they only contribute fields and
behaviour to their subclasses (OOP inheritance + code reuse).
"""

from django.conf import settings
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Adds creation and last-update timestamps to any model that inherits it."""

    created_at = models.DateTimeField(default=timezone.now, editable=False, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @property
    def age(self):
        """Time elapsed since the record was created."""
        return timezone.now() - self.created_at


class ActivatableQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def inactive(self):
        return self.filter(is_active=False)


class ActivatableModel(TimeStampedModel):
    """
    A record that can be switched on and off instead of being deleted.

    State is changed only through ``activate()`` / ``deactivate()`` so callers
    never need to know how the flag is stored (encapsulation).
    """

    is_active = models.BooleanField(default=True, db_index=True)

    objects = ActivatableQuerySet.as_manager()

    class Meta:
        abstract = True

    def activate(self, commit: bool = True) -> None:
        self.is_active = True
        if commit:
            self.save(update_fields=["is_active", "updated_at"])

    def deactivate(self, commit: bool = True) -> None:
        self.is_active = False
        if commit:
            self.save(update_fields=["is_active", "updated_at"])

    def toggle_active(self) -> bool:
        """Flip the active flag and return the new value."""
        if self.is_active:
            self.deactivate()
        else:
            self.activate()
        return self.is_active


class Notification(TimeStampedModel):
    """An in-app message shown to a user, e.g. 'Your complaint was resolved'."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    complaint = models.ForeignKey(
        "complaints.Complaint", on_delete=models.CASCADE, related_name="notifications", null=True, blank=True
    )
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"To {self.recipient}: {self.message}"

    def mark_read(self) -> None:
        if not self.is_read:
            self.is_read = True
            self.save(update_fields=["is_read", "updated_at"])
