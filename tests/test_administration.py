"""Administrator operations: assignment, status changes, resolutions, departments, categories."""

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse

from complaints.models import Category, Complaint, ComplaintStatusHistory, Status
from core.exceptions import (
    DepartmentInUseError,
    InactiveDepartmentError,
    InvalidStatusTransition,
    ResolutionDetailsRequired,
    ServiceError,
)
from departments.models import Department
from departments.services import DepartmentService


@pytest.fixture
def complaint(submit, citizen):
    return submit(citizen)


@pytest.mark.django_db
class TestWorkflowService:
    def test_assign_department_records_history(self, complaint, workflow, admin_user, departments):
        dept = departments["Roads and Infrastructure"]
        assert workflow.assign_department(complaint, dept, admin_user, "Urgent")
        complaint.refresh_from_db()
        assert complaint.department == dept
        entry = complaint.history.first()
        assert entry.event == ComplaintStatusHistory.Event.ASSIGNMENT
        assert entry.updated_by == admin_user
        assert "Roads and Infrastructure" in entry.remarks and "Urgent" in entry.remarks

    def test_cannot_assign_inactive_department(self, complaint, workflow, admin_user, departments):
        dept = departments["Water Services"]
        dept.deactivate()
        with pytest.raises(InactiveDepartmentError):
            workflow.assign_department(complaint, dept, admin_user)

    def test_status_change_records_full_history(self, complaint, workflow, admin_user, departments):
        workflow.assign_department(complaint, departments["Roads and Infrastructure"], admin_user)
        workflow.change_status(complaint, Status.IN_PROGRESS, admin_user, "Crew dispatched")
        entry = complaint.history.filter(event=ComplaintStatusHistory.Event.STATUS_CHANGE).get()
        assert (entry.previous_status, entry.new_status) == (Status.PENDING, Status.IN_PROGRESS)
        assert entry.remarks == "Crew dispatched"
        assert entry.updated_by == admin_user
        assert entry.timestamp is not None

    def test_in_progress_requires_department(self, complaint, workflow, admin_user):
        with pytest.raises(InvalidStatusTransition):
            workflow.change_status(complaint, Status.IN_PROGRESS, admin_user)

    def test_resolve_requires_details(self, complaint, workflow, admin_user):
        with pytest.raises(ResolutionDetailsRequired):
            workflow.change_status(complaint, Status.RESOLVED, admin_user, resolution_details="   ")
        complaint.refresh_from_db()
        assert complaint.status == Status.PENDING

    def test_resolve_with_details(self, complaint, workflow, admin_user):
        workflow.change_status(complaint, Status.RESOLVED, admin_user, "Done", "Pothole filled with asphalt.")
        complaint.refresh_from_db()
        assert complaint.status == Status.RESOLVED
        assert complaint.resolution_details == "Pothole filled with asphalt."
        assert complaint.resolved_at is not None

    def test_invalid_transition_rejected(self, complaint, workflow, admin_user):
        workflow.change_status(complaint, Status.RESOLVED, admin_user, resolution_details="Fixed")
        with pytest.raises(InvalidStatusTransition):
            workflow.change_status(complaint, Status.PENDING, admin_user)

    def test_unknown_status_rejected(self, complaint, workflow, admin_user):
        with pytest.raises(InvalidStatusTransition):
            workflow.change_status(complaint, "CLOSED", admin_user)

    def test_reopen_clears_resolved_at(self, complaint, workflow, admin_user, departments):
        workflow.assign_department(complaint, departments["Roads and Infrastructure"], admin_user)
        workflow.change_status(complaint, Status.RESOLVED, admin_user, resolution_details="Fixed")
        workflow.change_status(complaint, Status.IN_PROGRESS, admin_user, "Problem returned")
        complaint.refresh_from_db()
        assert complaint.status == Status.IN_PROGRESS and complaint.resolved_at is None

    def test_citizen_cannot_use_workflow(self, complaint, workflow, citizen):
        with pytest.raises(ServiceError):
            workflow.change_status(complaint, Status.RESOLVED, citizen, resolution_details="hack")

    def test_status_change_notifies_citizen(self, complaint, workflow, admin_user, citizen):
        before = citizen.notifications.count()
        workflow.change_status(complaint, Status.RESOLVED, admin_user, resolution_details="Fixed")
        assert citizen.notifications.count() == before + 1
        assert "resolved" in citizen.notifications.first().message

    def test_db_constraint_resolved_requires_details(self, complaint):
        with pytest.raises(IntegrityError), transaction.atomic():
            Complaint.objects.filter(pk=complaint.pk).update(status=Status.RESOLVED, resolution_details="")

    def test_history_is_immutable(self, complaint):
        entry = complaint.history.first()
        entry.remarks = "tampered"
        with pytest.raises(ValueError):
            entry.save()


@pytest.mark.django_db
class TestManageView:
    def url(self, c):
        return reverse("complaints:manage", args=[c.reference])

    def test_assign_and_progress(self, admin_client, complaint, departments):
        dept = departments["Roads and Infrastructure"]
        r = admin_client.post(self.url(complaint), {"department": dept.pk, "status": "IN_PROGRESS", "remarks": "Team sent"})
        assert r.status_code == 302
        complaint.refresh_from_db()
        assert complaint.department == dept and complaint.status == Status.IN_PROGRESS

    def test_resolve_without_details_shows_error(self, admin_client, complaint, departments):
        r = admin_client.post(self.url(complaint), {"department": "", "status": "RESOLVED", "resolution_details": ""})
        assert r.status_code == 400
        assert b"Resolution details are required" in r.content
        complaint.refresh_from_db()
        assert complaint.status == Status.PENDING

    def test_in_progress_without_department_shows_error(self, admin_client, complaint):
        r = admin_client.post(self.url(complaint), {"department": "", "status": "IN_PROGRESS"})
        assert r.status_code == 400
        complaint.refresh_from_db()
        assert complaint.status == Status.PENDING

    def test_disallowed_status_rejected_by_form(self, admin_client, complaint, workflow, admin_user):
        workflow.change_status(complaint, Status.RESOLVED, admin_user, resolution_details="Fixed")
        r = admin_client.post(self.url(complaint), {"status": "PENDING", "resolution_details": "Fixed"})
        assert r.status_code == 400
        complaint.refresh_from_db()
        assert complaint.status == Status.RESOLVED

    def test_remark_only(self, admin_client, complaint):
        admin_client.post(self.url(complaint), {"status": "PENDING", "remarks": "We are reviewing this."})
        assert complaint.history.filter(event="NOTE", remarks="We are reviewing this.").exists()

    def test_no_change_message(self, admin_client, complaint):
        r = admin_client.post(self.url(complaint), {"status": "PENDING"}, follow=True)
        assert b"No changes were made" in r.content

    def test_manage_requires_post(self, admin_client, complaint):
        assert admin_client.get(self.url(complaint)).status_code == 405


@pytest.mark.django_db
class TestDepartments:
    def test_create_department(self, admin_client):
        r = admin_client.post(reverse("departments:create"), {"name": "Parks", "description": "Parks", "is_active": "on"})
        assert r.status_code == 302
        assert Department.objects.filter(name="Parks", is_active=True).exists()

    def test_duplicate_name_rejected(self, admin_client, departments):
        r = admin_client.post(reverse("departments:create"), {"name": "water services"})
        assert r.status_code == 200 and "name" in r.context["form"].errors

    def test_edit_department(self, admin_client, departments):
        d = departments["Water Services"]
        admin_client.post(reverse("departments:update", args=[d.pk]), {"name": "Water & Sewerage", "is_active": "on"})
        d.refresh_from_db()
        assert d.name == "Water & Sewerage"

    def test_toggle_department(self, admin_client, departments):
        d = departments["Water Services"]
        admin_client.post(reverse("departments:toggle", args=[d.pk]))
        d.refresh_from_db()
        assert not d.is_active
        admin_client.post(reverse("departments:toggle", args=[d.pk]))
        d.refresh_from_db()
        assert d.is_active

    def test_delete_unused_department(self, admin_client, departments):
        d = departments["General Public Services"]
        admin_client.post(reverse("departments:delete", args=[d.pk]))
        assert not Department.objects.filter(pk=d.pk).exists()

    def test_cannot_delete_department_in_use(self, admin_client, complaint, workflow, admin_user, departments):
        d = departments["Roads and Infrastructure"]
        workflow.assign_department(complaint, d, admin_user)
        r = admin_client.post(reverse("departments:delete", args=[d.pk]), follow=True)
        assert Department.objects.filter(pk=d.pk).exists()
        assert b"cannot be deleted" in r.content
        with pytest.raises(DepartmentInUseError):
            DepartmentService.delete(d)

    def test_citizen_cannot_manage_departments(self, citizen_client, departments):
        d = departments["Water Services"]
        assert citizen_client.post(reverse("departments:toggle", args=[d.pk])).status_code == 403
        assert citizen_client.post(reverse("departments:delete", args=[d.pk])).status_code == 403
        d.refresh_from_db()
        assert d.is_active


@pytest.mark.django_db
class TestCategories:
    def test_create_and_toggle_category(self, admin_client, departments):
        r = admin_client.post(
            reverse("complaints:category_create"),
            {"name": "Public Transport", "code": "transport", "icon": "bus-front", "is_active": "on"},
        )
        assert r.status_code == 302
        cat = Category.objects.get(code="transport")
        admin_client.post(reverse("complaints:category_toggle", args=[cat.pk]))
        cat.refresh_from_db()
        assert not cat.is_active

    def test_inactive_category_hidden_from_form(self, citizen_client, categories):
        categories["water"].deactivate()
        r = citizen_client.get(reverse("complaints:create"))
        assert categories["water"] not in r.context["form"].fields["category"].queryset
