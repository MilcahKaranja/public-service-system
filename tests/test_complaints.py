"""Complaint submission, references, ownership, search and history."""

import re

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from complaints.models import Complaint, ComplaintStatusHistory, Status
from complaints.reference import ReferenceGenerator
from core.exceptions import InvalidComplaintSubmission

REF_RE = re.compile(r"^PSR-\d{4}-\d{5}$")


def form_data(categories, **overrides):
    data = {
        "title": "Streetlight broken at bus stop",
        "category": categories["electricity"].pk,
        "location": "Ngong Road, opposite Prestige Plaza",
        "description": "The streetlight has been off for weeks, the area is unsafe at night.",
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
class TestSubmission:
    def test_successful_submission_via_http(self, citizen_client, citizen, categories):
        response = citizen_client.post(reverse("complaints:create"), form_data(categories))
        complaint = Complaint.objects.get()
        assert response.status_code == 302
        assert response.url == reverse("complaints:submitted", args=[complaint.reference])
        assert complaint.citizen == citizen
        assert complaint.status == Status.PENDING
        assert complaint.department is None
        assert complaint.created_at.date() == timezone.localdate()
        assert REF_RE.match(complaint.reference)

        confirmation = citizen_client.get(response.url)
        assert complaint.reference.encode() in confirmation.content
        assert b"Complaint submitted" in confirmation.content

    def test_complaint_visible_in_both_dashboards(self, citizen_client, admin_client, categories):
        citizen_client.post(reverse("complaints:create"), form_data(categories))
        ref = Complaint.objects.get().reference.encode()
        assert ref in citizen_client.get(reverse("complaints:citizen_dashboard")).content
        assert ref in admin_client.get(reverse("complaints:admin_dashboard")).content

    @pytest.mark.parametrize("missing", ["title", "category", "location", "description"])
    def test_required_field_validation(self, citizen_client, categories, missing):
        data = form_data(categories)
        data[missing] = ""
        response = citizen_client.post(reverse("complaints:create"), data)
        assert response.status_code == 200
        assert missing in response.context["form"].errors
        assert not Complaint.objects.exists()

    def test_too_short_values_rejected(self, citizen_client, categories):
        response = citizen_client.post(reverse("complaints:create"), form_data(categories, title="abc", description="short"))
        assert {"title", "description"} <= response.context["form"].errors.keys()

    def test_inactive_category_rejected(self, citizen_client, categories):
        categories["water"].deactivate()
        response = citizen_client.post(reverse("complaints:create"), form_data(categories, category=categories["water"].pk))
        assert "category" in response.context["form"].errors

    def test_citizen_cannot_set_reference_status_or_department(self, citizen_client, categories, departments):
        data = form_data(categories, reference="HACK-1", status="RESOLVED", department=departments["Water Services"].pk)
        citizen_client.post(reverse("complaints:create"), data)
        c = Complaint.objects.get()
        assert c.reference != "HACK-1" and c.status == Status.PENDING and c.department is None

    def test_service_rejects_admin_submission(self, submit, admin_user):
        with pytest.raises(InvalidComplaintSubmission):
            submit(admin_user)

    def test_service_rejects_missing_fields(self, submit, citizen):
        with pytest.raises(InvalidComplaintSubmission):
            submit(citizen, title="   ")

    def test_initial_history_entry(self, submit, citizen):
        c = submit(citizen)
        entry = c.history.get()
        assert entry.event == ComplaintStatusHistory.Event.SUBMITTED
        assert entry.previous_status == ""
        assert entry.new_status == Status.PENDING
        assert entry.updated_by == citizen

    def test_submission_notifies_citizen(self, submit, citizen):
        c = submit(citizen)
        assert citizen.notifications.filter(complaint=c).exists()


@pytest.mark.django_db
class TestReferences:
    def test_references_are_sequential_and_unique(self, submit, citizen):
        refs = [submit(citizen).reference for _ in range(5)]
        year = timezone.localdate().year
        assert refs == [f"PSR-{year}-{i:05d}" for i in range(1, 6)]
        assert len(set(refs)) == 5

    def test_database_enforces_unique_reference(self, submit, citizen, categories):
        c = submit(citizen)
        with pytest.raises(IntegrityError), transaction.atomic():
            Complaint.objects.create(
                reference=c.reference, title="x", description="y", category=categories["roads"],
                location="z", citizen=citizen,
            )

    def test_generator_parse(self):
        parsed = ReferenceGenerator.parse("psr-2026-00042")
        assert parsed.year == 2026 and parsed.sequence == 42 and str(parsed) == "PSR-2026-00042"
        assert ReferenceGenerator.parse("not-a-ref") is None

    def test_sequence_restarts_per_year(self, submit, citizen):
        submit(citizen)
        assert ReferenceGenerator(year=1999).next_reference() == "PSR-1999-00001"

    def test_collision_retry(self, submit, citizen, categories, monkeypatch):
        """If the generated reference already exists, the service retries with the next number."""
        first = submit(citizen)
        monkeypatch.setattr(ReferenceGenerator, "_last_sequence", lambda self: 0)
        second = submit(citizen)
        assert second.reference != first.reference


@pytest.mark.django_db
class TestOwnership:
    def test_owner_can_view(self, citizen_client, submit, citizen):
        c = submit(citizen)
        assert citizen_client.get(c.get_absolute_url()).status_code == 200

    def test_other_citizen_gets_403(self, other_client, submit, citizen):
        c = submit(citizen)
        response = other_client.get(c.get_absolute_url())
        assert response.status_code == 403
        assert c.title.encode() not in response.content

    def test_other_citizen_cannot_open_confirmation_page(self, other_client, submit, citizen):
        c = submit(citizen)
        assert other_client.get(reverse("complaints:submitted", args=[c.reference])).status_code == 404

    def test_admin_can_view_any(self, admin_client, submit, citizen):
        c = submit(citizen)
        response = admin_client.get(c.get_absolute_url())
        assert response.status_code == 200
        assert b"Manage complaint" in response.content

    def test_citizen_sees_no_manage_panel(self, citizen_client, submit, citizen):
        c = submit(citizen)
        assert b"Manage complaint" not in citizen_client.get(c.get_absolute_url()).content

    def test_list_only_shows_own(self, citizen_client, submit, citizen, other_citizen):
        mine = submit(citizen, title="My own complaint here")
        theirs = submit(other_citizen, title="Somebody else complaint")
        content = citizen_client.get(reverse("complaints:my_list")).content
        assert mine.reference.encode() in content
        assert theirs.reference.encode() not in content

    def test_track_other_citizens_reference_reveals_nothing(self, other_client, submit, citizen):
        c = submit(citizen)
        response = other_client.get(reverse("complaints:track"), {"ref": c.reference}, follow=True)
        assert b"No complaint with reference" in response.content
        assert c.title.encode() not in response.content

    def test_unknown_reference_404(self, citizen_client):
        assert citizen_client.get(reverse("complaints:detail", args=["PSR-2026-99999"])).status_code == 404

    def test_citizen_cannot_post_management_form(self, citizen_client, submit, citizen, departments):
        c = submit(citizen)
        response = citizen_client.post(
            reverse("complaints:manage", args=[c.reference]),
            {"status": "RESOLVED", "resolution_details": "done", "department": departments["Water Services"].pk},
        )
        assert response.status_code == 403
        c.refresh_from_db()
        assert c.status == Status.PENDING


@pytest.mark.django_db
class TestSearch:
    @pytest.fixture
    def data(self, submit, citizen, other_citizen):
        return {
            "road": submit(citizen, "roads", title="Pothole on Ngong Road"),
            "water": submit(citizen, "water", title="No water in Umoja", location="Umoja Estate"),
            "other": submit(other_citizen, "roads", title="Road flooding in Kasarani"),
        }

    def test_track_by_reference_redirects_to_detail(self, citizen_client, data):
        c = data["water"]
        response = citizen_client.get(reverse("complaints:track"), {"ref": c.reference.lower()})
        assert response.status_code == 302 and response.url == c.get_absolute_url()

    def test_search_by_reference(self, citizen_client, data):
        r = citizen_client.get(reverse("complaints:my_list"), {"q": data["road"].reference})
        assert list(r.context["complaints"]) == [data["road"]]

    def test_filter_by_category(self, citizen_client, data, categories):
        r = citizen_client.get(reverse("complaints:my_list"), {"category": categories["water"].pk})
        assert list(r.context["complaints"]) == [data["water"]]

    def test_search_by_text(self, citizen_client, data):
        r = citizen_client.get(reverse("complaints:my_list"), {"q": "umoja"})
        assert list(r.context["complaints"]) == [data["water"]]

    def test_admin_search_across_all(self, admin_client, data, categories):
        r = admin_client.get(reverse("complaints:manage_list"), {"category": categories["roads"].pk})
        assert set(r.context["complaints"]) == {data["road"], data["other"]}

    def test_admin_status_and_department_filters(self, admin_client, data, workflow, admin_user, departments):
        workflow.assign_department(data["other"], departments["Roads and Infrastructure"], admin_user)
        workflow.change_status(data["other"], Status.IN_PROGRESS, admin_user)
        r = admin_client.get(reverse("complaints:manage_list"), {"status": "IN_PROGRESS"})
        assert list(r.context["complaints"]) == [data["other"]]
        r = admin_client.get(reverse("complaints:manage_list"), {"department": departments["Roads and Infrastructure"].pk})
        assert list(r.context["complaints"]) == [data["other"]]
        r = admin_client.get(reverse("complaints:manage_list"), {"unassigned": "1"})
        assert data["other"] not in r.context["complaints"]

    def test_sql_injection_attempt_is_harmless(self, citizen_client, data):
        r = citizen_client.get(reverse("complaints:my_list"), {"q": "' OR 1=1 --"})
        assert r.status_code == 200
        assert list(r.context["complaints"]) == []

    def test_invalid_date_range(self, citizen_client, data):
        r = citizen_client.get(reverse("complaints:my_list"), {"date_from": "2026-12-31", "date_to": "2026-01-01"})
        assert r.status_code == 200
        assert "date_to" in r.context["filter_form"].errors
