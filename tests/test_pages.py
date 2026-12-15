"""Smoke tests: every page renders and every navigation link resolves."""

import re

import pytest
from django.core.management import call_command
from django.urls import reverse

from accounts.models import Citizen
from complaints.models import Complaint


@pytest.mark.django_db
def test_public_pages(client):
    for name in ["core:home", "accounts:login", "accounts:register"]:
        assert client.get(reverse(name)).status_code == 200


@pytest.mark.django_db
def test_homepage_sections(client, categories):
    html = client.get(reverse("core:home")).content.decode()
    for text in ["How it works", "Track your complaint", "What would you like to report?", "Roads", "Sanitation"]:
        assert text in html


@pytest.mark.django_db
def test_custom_404_page(client):
    r = client.get("/no-such-page/")
    assert r.status_code == 404


@pytest.mark.django_db
def test_seed_demo_is_idempotent():
    call_command("seed_demo")
    counts = (Complaint.objects.count(), Citizen.objects.count())
    call_command("seed_demo")
    assert (Complaint.objects.count(), Citizen.objects.count()) == counts
    assert counts[0] == 9
    assert set(Complaint.objects.values_list("status", flat=True)) == {"PENDING", "IN_PROGRESS", "RESOLVED"}


def _internal_links(html):
    return {h for h in re.findall(r'href="(/[^"#]*)', html) if not h.startswith("/static/") and not h.startswith("/django-admin")}


@pytest.mark.django_db
@pytest.mark.parametrize("who", ["admin", "citizen"])
def test_all_links_on_pages_work(who, client):
    """Crawl every internal link reachable from the dashboard (two levels) and expect no errors."""
    call_command("seed_demo")
    email = "admin@demo.local" if who == "admin" else "amina@demo.local"
    from accounts.models import User

    client.force_login(User.objects.get(email=email))
    start = reverse("core:dashboard")
    seen, frontier = set(), {start}
    for _depth in range(2):
        nxt = set()
        for url in frontier - seen:
            seen.add(url)
            r = client.get(url, follow=True)
            assert r.status_code == 200, f"{url} -> {r.status_code}"
            if "text/html" in r.get("Content-Type", ""):
                nxt |= _internal_links(r.content.decode())
        frontier = nxt
    assert len(seen) > 8
