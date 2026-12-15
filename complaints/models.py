"""
Complaint domain models.

* ``Category``  - type of public-service problem (Roads, Sanitation, ...).
* ``Complaint`` - one report submitted by a citizen.
* ``ComplaintStatusHistory`` - an audit trail entry for every change.

``Category`` and ``Complaint`` inherit timestamp (and activation) behaviour
from the abstract classes in ``core.models``.
"""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.urls import reverse

from core.models import ActivatableModel, ActivatableQuerySet, TimeStampedModel


class Status(models.TextChoices):
    PENDING = "PENDING", "Pending"
    IN_PROGRESS = "IN_PROGRESS", "In Progress"
    RESOLVED = "RESOLVED", "Resolved"


class Category(ActivatableModel):
    name = models.CharField(max_length=80, unique=True)
    code = models.SlugField(max_length=30, unique=True, help_text="Short identifier, e.g. 'roads'.")
    description = models.CharField(max_length=255, blank=True)
    icon = models.CharField(max_length=40, default="tag", help_text="Bootstrap Icons name, e.g. 'cone-striped'.")
    default_department = models.ForeignKey(
        "departments.Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="default_for_categories",
        help_text="Suggested department when an administrator assigns a complaint of this category.",
    )

    objects = ActivatableQuerySet.as_manager()

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [models.UniqueConstraint(Lower("name"), name="category_name_ci_unique")]

    def __str__(self) -> str:
        return self.name


class ComplaintQuerySet(models.QuerySet):
    def for_citizen(self, user):
        return self.filter(citizen=user)

    def with_related(self):
        return self.select_related("category", "department", "citizen")

    def pending(self):
        return self.filter(status=Status.PENDING)

    def in_progress(self):
        return self.filter(status=Status.IN_PROGRESS)

    def resolved(self):
        return self.filter(status=Status.RESOLVED)

    def open(self):
        return self.exclude(status=Status.RESOLVED)

    def search(self, term: str):
        """Case-insensitive search across reference, title, location and category.

        The ORM parameterises every value, so user input can never be
        executed as SQL.
        """
        term = (term or "").strip()
        if not term:
            return self
        return self.filter(
            Q(reference__iexact=term)
            | Q(reference__icontains=term)
            | Q(title__icontains=term)
            | Q(location__icontains=term)
            | Q(category__name__icontains=term)
        )


class Complaint(TimeStampedModel):
    reference = models.CharField(max_length=20, unique=True, editable=False, db_index=True)
    title = models.CharField(max_length=150)
    description = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="complaints")
    location = models.CharField("physical location", max_length=255)
    citizen = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="complaints")
    department = models.ForeignKey(
        "departments.Department",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="complaints",
        verbose_name="assigned department",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    resolution_details = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    objects = ComplaintQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=[s.value for s in Status]), name="complaint_status_valid"
            ),
            models.CheckConstraint(
                condition=~Q(status=Status.RESOLVED) | ~Q(resolution_details=""),
                name="complaint_resolved_requires_details",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.reference} - {self.title}"

    def get_absolute_url(self) -> str:
        return reverse("complaints:detail", args=[self.reference])

    # --- Read-only views of the complaint's state ----------------------------
    @property
    def submitted_at(self):
        return self.created_at

    @property
    def state(self):
        """The state object (Pending/InProgress/Resolved) for the current status."""
        from .states import ComplaintState

        return ComplaintState.for_status(self.status)

    @property
    def is_resolved(self) -> bool:
        return self.status == Status.RESOLVED

    @property
    def is_open(self) -> bool:
        return not self.is_resolved

    @property
    def allowed_next_statuses(self) -> list[str]:
        return list(self.state.allowed_next)

    def can_transition_to(self, new_status: str) -> bool:
        return self.state.can_transition_to(new_status)


class ComplaintStatusHistory(models.Model):
    """Immutable audit record of something that happened to a complaint."""

    class Event(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        STATUS_CHANGE = "STATUS_CHANGE", "Status changed"
        ASSIGNMENT = "ASSIGNMENT", "Department assigned"
        NOTE = "NOTE", "Remark added"

    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="history")
    event = models.CharField(max_length=20, choices=Event.choices, default=Event.STATUS_CHANGE)
    previous_status = models.CharField(max_length=20, choices=Status.choices, blank=True)
    new_status = models.CharField(max_length=20, choices=Status.choices)
    remarks = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="complaint_updates"
    )
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-timestamp", "-id"]
        verbose_name = "complaint status history"
        verbose_name_plural = "complaint status history"

    def __str__(self) -> str:
        return f"{self.complaint.reference}: {self.previous_status or '-'} -> {self.new_status}"

    @property
    def is_status_change(self) -> bool:
        return bool(self.previous_status) and self.previous_status != self.new_status

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValueError("Status history entries are immutable and cannot be edited.")
        super().save(*args, **kwargs)
