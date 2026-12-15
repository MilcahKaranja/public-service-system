"""
Complaint business logic.

Views never change a complaint directly; they call one of these services.
That keeps the rules (reference generation, valid status transitions,
mandatory resolution details, history recording, notifications) in one place
and makes them easy to test.

``ComplaintService`` is the shared parent: it owns the notifier and the
history-recording helper that both concrete services inherit.
"""

import logging

from django.db import IntegrityError, transaction

from accounts.models import User
from core.exceptions import (
    InactiveDepartmentError,
    InvalidComplaintSubmission,
    InvalidStatusTransition,
    ReferenceGenerationError,
    ServiceError,
)
from core.notifications import Notifier, default_notifier
from departments.models import Department

from .models import Category, Complaint, ComplaintStatusHistory, Status
from .reference import ReferenceGenerator
from .states import ComplaintState

logger = logging.getLogger("psr.complaints")


class ComplaintService:
    """Common behaviour for the complaint services."""

    def __init__(self, notifier: Notifier | None = None):
        self._notifier = notifier or default_notifier()

    @property
    def notifier(self) -> Notifier:
        return self._notifier

    @staticmethod
    def _record(complaint, *, event, previous, new, remarks="", by=None) -> ComplaintStatusHistory:
        return ComplaintStatusHistory.objects.create(
            complaint=complaint,
            event=event,
            previous_status=previous or "",
            new_status=new,
            remarks=(remarks or "").strip(),
            updated_by=by,
        )


class ComplaintSubmissionService(ComplaintService):
    """Creates new complaints on behalf of citizens."""

    MAX_REFERENCE_ATTEMPTS = 5
    REQUIRED_FIELDS = ("title", "description", "category", "location")

    def validate(self, citizen: User, data: dict) -> None:
        if citizen is None or not citizen.is_authenticated:
            raise InvalidComplaintSubmission("You must be logged in to submit a complaint.")
        if not citizen.is_citizen:
            raise InvalidComplaintSubmission("Only citizen accounts can submit complaints.")
        missing = [f for f in self.REQUIRED_FIELDS if not data.get(f) or (isinstance(data[f], str) and not data[f].strip())]
        if missing:
            raise InvalidComplaintSubmission(f"Missing required information: {', '.join(missing)}.")
        category = data["category"]
        if not isinstance(category, Category) or not category.is_active:
            raise InvalidComplaintSubmission("Please choose a valid complaint category.")

    def submit(self, citizen: User, data: dict) -> Complaint:
        """
        Validate, save, give a unique reference, link to the citizen, set
        PENDING, record history and notify. Returns the saved complaint.
        """
        self.validate(citizen, data)
        generator = ReferenceGenerator()
        for attempt in range(self.MAX_REFERENCE_ATTEMPTS):
            try:
                with transaction.atomic():
                    complaint = Complaint.objects.create(
                        reference=generator.next_reference(offset=attempt),
                        title=data["title"].strip(),
                        description=data["description"].strip(),
                        category=data["category"],
                        location=data["location"].strip(),
                        citizen=citizen,
                        status=Status.PENDING,
                    )
                    self._record(
                        complaint,
                        event=ComplaintStatusHistory.Event.SUBMITTED,
                        previous="",
                        new=Status.PENDING,
                        remarks="Complaint submitted by citizen.",
                        by=citizen,
                    )
                break
            except IntegrityError:
                logger.warning("Reference collision on attempt %s, retrying", attempt + 1)
        else:
            raise ReferenceGenerationError()

        self.notifier.send(
            citizen, f"Complaint {complaint.reference} received. We will review it shortly.", complaint
        )
        for admin in User.objects.filter(role="ADMINISTRATOR", is_active=True):
            self.notifier.send(admin, f"New complaint {complaint.reference}: {complaint.title}", complaint)
        return complaint


class ComplaintWorkflowService(ComplaintService):
    """Administrator operations: assign, change status, resolve, add remarks."""

    @staticmethod
    def _ensure_admin(user: User) -> None:
        if user is None or not user.is_authenticated or not user.is_administrator or not user.is_active:
            raise ServiceError("Only administrators can manage complaints.")

    def assign_department(self, complaint: Complaint, department: Department | None, admin: User, remarks: str = "") -> bool:
        """Assign (or clear) the department. Returns True if something changed."""
        self._ensure_admin(admin)
        if department is not None and not department.is_active:
            raise InactiveDepartmentError()
        if complaint.department_id == (department.pk if department else None):
            return False
        complaint.department = department
        complaint.save(update_fields=["department", "updated_at"])
        text = f"Assigned to {department.name}." if department else "Department assignment removed."
        if remarks:
            text = f"{text} {remarks.strip()}"
        self._record(
            complaint,
            event=ComplaintStatusHistory.Event.ASSIGNMENT,
            previous=complaint.status,
            new=complaint.status,
            remarks=text,
            by=admin,
        )
        if department:
            self.notifier.send(
                complaint.citizen, f"Your complaint {complaint.reference} was assigned to {department.name}.", complaint
            )
        return True

    def change_status(
        self, complaint: Complaint, new_status: str, admin: User, remarks: str = "", resolution_details: str = ""
    ) -> bool:
        """Move the complaint to ``new_status`` following the state rules."""
        self._ensure_admin(admin)
        if new_status == complaint.status:
            if new_status == Status.RESOLVED and resolution_details.strip() and resolution_details.strip() != complaint.resolution_details:
                complaint.resolution_details = resolution_details.strip()
                complaint.save(update_fields=["resolution_details", "updated_at"])
                self._record(
                    complaint, event=ComplaintStatusHistory.Event.NOTE, previous=complaint.status,
                    new=complaint.status, remarks=f"Resolution details updated. {remarks}".strip(), by=admin,
                )
                return True
            return False

        current: ComplaintState = complaint.state
        target: ComplaintState = ComplaintState.for_status(new_status)
        if not current.can_transition_to(target.code):
            raise InvalidStatusTransition(f"A complaint cannot move from {current.label} to {target.label}.")
        target.validate_entry(complaint, resolution_details)

        previous = complaint.status
        with transaction.atomic():
            target.on_enter(complaint, resolution_details)
            complaint.status = target.code
            complaint.save()
            self._record(
                complaint,
                event=ComplaintStatusHistory.Event.STATUS_CHANGE,
                previous=previous,
                new=target.code,
                remarks=remarks,
                by=admin,
            )
        self.notifier.send(complaint.citizen, target.citizen_message(complaint), complaint)
        return True

    def add_remark(self, complaint: Complaint, admin: User, remarks: str) -> None:
        self._ensure_admin(admin)
        if not remarks.strip():
            raise ServiceError("A remark cannot be empty.")
        self._record(
            complaint, event=ComplaintStatusHistory.Event.NOTE, previous=complaint.status,
            new=complaint.status, remarks=remarks, by=admin,
        )
        self.notifier.send(complaint.citizen, f"An administrator added a note to {complaint.reference}.", complaint)

    def update(
        self,
        complaint: Complaint,
        admin: User,
        *,
        department: Department | None,
        status: str,
        remarks: str = "",
        resolution_details: str = "",
    ) -> list[str]:
        """
        Apply the administrator 'manage complaint' form in one transaction and
        return a list of human-readable changes that were made.
        """
        changes: list[str] = []
        with transaction.atomic():
            if self.assign_department(complaint, department, admin):
                changes.append(f"department set to {department.name}" if department else "department cleared")
            status_changed = self.change_status(complaint, status, admin, remarks, resolution_details)
            if status_changed:
                changes.append(f"status is now {complaint.get_status_display()}")
            elif remarks.strip():
                self.add_remark(complaint, admin, remarks)
                changes.append("remark added")
        return changes
