"""
End-to-end HTTP integration test of the complete workflow (17 steps from the brief),
using real login with passwords, CSRF-checking client and the real URLs.
"""

import re

import pytest
from django.test import Client
from django.urls import reverse

from accounts.models import Administrator
from complaints.models import Complaint, Status

ADMIN_PASSWORD = "Admin-Pass-2026!"
CITIZEN_PASSWORD = "Citizen-Pass-2026!"


def csrf_post(client, url, data, follow=False):
    """POST like a browser: fetch the page first to obtain the CSRF token."""
    page = client.get(url)
    token = page.cookies.get("csrftoken").value if page.cookies.get("csrftoken") else client.cookies["csrftoken"].value
    return client.post(url, {**data, "csrfmiddlewaretoken": token}, follow=follow)


@pytest.mark.django_db
def test_complete_workflow(categories, departments):
    Administrator.objects.create_superuser(email="officer@city.local", full_name="Officer Admin", password=ADMIN_PASSWORD)
    browser = Client(enforce_csrf_checks=True)

    # 1. Open the homepage
    home = browser.get(reverse("core:home"))
    assert home.status_code == 200 and b"Track your complaint" in home.content
    initial_total = home.context["stats"]["total"]

    # 2. Register a citizen
    r = csrf_post(browser, reverse("accounts:register"), {
        "full_name": "Mary Atieno", "email": "mary@example.org", "phone_number": "",
        "password1": CITIZEN_PASSWORD, "password2": CITIZEN_PASSWORD,
    })
    assert r.status_code == 302
    csrf_post(browser, reverse("accounts:logout"), {}) if False else browser.post(
        reverse("accounts:logout"), {"csrfmiddlewaretoken": browser.cookies["csrftoken"].value}
    )

    # 3. Log in as the citizen
    r = csrf_post(browser, reverse("accounts:login"), {"username": "mary@example.org", "password": CITIZEN_PASSWORD})
    assert r.status_code == 302 and r.url == reverse("complaints:citizen_dashboard")

    # 4. Submit a complaint
    r = csrf_post(browser, reverse("complaints:create"), {
        "title": "Garbage not collected in Block B",
        "category": categories["sanitation"].pk,
        "location": "Riverside Estate, Block B",
        "description": "Garbage has not been collected for ten days and is overflowing.",
    }, follow=True)
    assert r.status_code == 200

    # 5. Verify the generated reference
    complaint = Complaint.objects.get()
    assert re.match(r"^PSR-\d{4}-\d{5}$", complaint.reference)
    assert complaint.reference.encode() in r.content
    assert complaint.status == Status.PENDING

    # 6. View the complaint in the citizen dashboard
    dash = browser.get(reverse("complaints:citizen_dashboard"))
    assert complaint.reference.encode() in dash.content
    assert dash.context["stats"]["pending"] == 1

    # 7. Log out
    browser.post(reverse("accounts:logout"), {"csrfmiddlewaretoken": browser.cookies["csrftoken"].value})
    assert browser.get(reverse("complaints:citizen_dashboard")).status_code == 302

    # 8. Log in as administrator
    r = csrf_post(browser, reverse("accounts:login"), {"username": "officer@city.local", "password": ADMIN_PASSWORD})
    assert r.url == reverse("complaints:admin_dashboard")
    admin_dash = browser.get(reverse("complaints:admin_dashboard"))
    assert admin_dash.context["stats"]["pending"] == initial_total + 1

    # 9. Find the submitted complaint
    found = browser.get(reverse("complaints:manage_list"), {"q": complaint.reference})
    assert list(found.context["complaints"]) == [complaint]
    detail_url = complaint.get_absolute_url()
    manage_url = reverse("complaints:manage", args=[complaint.reference])
    token = lambda: browser.cookies["csrftoken"].value  # noqa: E731

    # 10-12. Assign a department, change to IN_PROGRESS, add remarks
    browser.get(detail_url)
    dept = departments["Sanitation Department"]
    r = browser.post(manage_url, {
        "csrfmiddlewaretoken": token(), "department": dept.pk, "status": "IN_PROGRESS",
        "remarks": "Collection truck scheduled for tomorrow morning.", "resolution_details": "",
    })
    assert r.status_code == 302
    complaint.refresh_from_db()
    assert complaint.department == dept and complaint.status == Status.IN_PROGRESS

    # 13-14. Resolve the complaint with resolution details
    r = browser.post(manage_url, {
        "csrfmiddlewaretoken": token(), "department": dept.pk, "status": "RESOLVED",
        "remarks": "Verified by supervisor.",
        "resolution_details": "All garbage collected; weekly collection restored.",
    })
    assert r.status_code == 302
    complaint.refresh_from_db()
    assert complaint.status == Status.RESOLVED and complaint.resolved_at

    # 17 (admin side). Dashboard statistics changed
    stats = browser.get(reverse("complaints:admin_dashboard")).context["stats"]
    assert stats["resolved"] == 1 and stats["pending"] == 0

    browser.post(reverse("accounts:logout"), {"csrfmiddlewaretoken": token()})

    # 15. Log back in as the citizen
    csrf_post(browser, reverse("accounts:login"), {"username": "mary@example.org", "password": CITIZEN_PASSWORD})

    # 16. Citizen sees all updates
    page = browser.get(detail_url)
    html = page.content.decode()
    assert "Sanitation Department" in html
    assert "Collection truck scheduled for tomorrow morning." in html
    assert "All garbage collected; weekly collection restored." in html
    assert "Verified by supervisor." in html
    assert [h.new_status for h in page.context["history"]][:2] == ["RESOLVED", "IN_PROGRESS"]

    # 17 (citizen side). Citizen dashboard statistics changed
    stats = browser.get(reverse("complaints:citizen_dashboard")).context["stats"]
    assert stats == {"total": 1, "pending": 0, "in_progress": 0, "resolved": 1}
    notes = browser.get(reverse("core:notifications")).content.decode()
    assert "resolved" in notes


@pytest.mark.django_db
def test_csrf_protection_enforced(categories, citizen):
    browser = Client(enforce_csrf_checks=True)
    browser.force_login(citizen)
    r = browser.post(reverse("complaints:create"), {
        "title": "No token title", "category": categories["roads"].pk, "location": "X street",
        "description": "This post has no CSRF token at all.",
    })
    assert r.status_code == 403
    assert not Complaint.objects.exists()
