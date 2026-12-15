"""
Real browser end-to-end tests (Playwright).

Uses the Chromium-based browser already installed on the machine (Microsoft
Edge or Google Chrome) through Playwright's ``channel`` option, so no browser
download is needed. Skipped automatically when Playwright or a browser is not
available.

Run only these tests:  pytest -m browser
Screenshots are written to docs/screenshots/.
"""

import os
from pathlib import Path

import pytest
from django.core.management import call_command

pytestmark = pytest.mark.browser

playwright_api = pytest.importorskip("playwright.sync_api")

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")  # Playwright runs an event loop in this thread

SHOTS = Path(__file__).resolve().parent.parent / "docs" / "screenshots"
DEMO_ADMIN = ("admin@demo.local", "DemoAdmin#2026")
DESKTOP = {"width": 1366, "height": 900}
ANDROID = {"width": 393, "height": 851}  # Pixel 7 sized viewport


@pytest.fixture(scope="module")
def browser():
    with playwright_api.sync_playwright() as p:
        instance = None
        for channel in (os.environ.get("PSR_BROWSER_CHANNEL"), "msedge", "chrome", None):
            try:
                instance = p.chromium.launch(channel=channel) if channel else p.chromium.launch()
                break
            except Exception:
                continue
        if instance is None:
            pytest.skip("No Chromium-based browser available for Playwright.")
        yield instance
        instance.close()


@pytest.fixture
def seeded(transactional_db, settings):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    call_command("seed_demo")


def new_page(browser, viewport, errors):
    context = browser.new_context(viewport=viewport, is_mobile=viewport is ANDROID, has_touch=viewport is ANDROID)
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    return page


def shot(page, name):
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / f"{name}.png"), full_page=True)


def login(page, base, email, password):
    page.goto(f"{base}/accounts/login/")
    page.fill("#id_username", email)
    page.fill("#id_password", password)
    page.click("main form button[type=submit]")
    page.wait_for_load_state("networkidle")


def logout(page):
    """Use the user menu (works on desktop and on the collapsed mobile menu)."""
    toggler = page.locator(".navbar-toggler")
    if toggler.is_visible():
        toggler.click()
    page.click(".nav-item.dropdown > a")
    page.click("text=Log out")
    page.wait_for_load_state("networkidle")


@pytest.mark.parametrize("viewport,label", [(DESKTOP, "desktop"), (ANDROID, "android")])
def test_full_workflow_in_browser(browser, live_server, seeded, viewport, label):
    errors: list[str] = []
    page = new_page(browser, viewport, errors)
    base = live_server.url
    email = f"e2e-{label}@example.org"

    # Homepage
    page.goto(base + "/")
    assert page.locator("h1").first.is_visible()
    shot(page, f"{label}-01-home")

    # Register
    page.goto(base + "/accounts/register/")
    page.fill("#id_full_name", "Browser Tester")
    page.fill("#id_email", email)
    page.fill("#id_password1", "Browser-Pass-2026!")
    page.fill("#id_password2", "Browser-Pass-2026!")
    shot(page, f"{label}-02-register")
    page.click("main form button[type=submit]")
    page.wait_for_url("**/complaints/dashboard/")
    assert "Welcome" in page.inner_text("h1")

    # Logout + login again as citizen
    logout(page)
    login(page, base, email, "Browser-Pass-2026!")
    assert page.url.endswith("/complaints/dashboard/")

    # Submit complaint
    page.goto(base + "/complaints/new/")
    page.fill("#id_title", "Streetlight out near the clinic")
    page.select_option("#id_category", label="Electricity")
    page.fill("#id_location", "Clinic Road, Ward 4")
    page.fill("#id_description", "The streetlight outside the clinic has been off for a week.")
    shot(page, f"{label}-03-submit")
    page.click("main form button[type=submit]")
    page.wait_for_url("**/submitted/")
    reference = page.inner_text("#complaint-reference").strip()
    assert reference.startswith("PSR-")
    shot(page, f"{label}-04-submitted")

    page.goto(base + "/complaints/dashboard/")
    assert reference in page.content()
    shot(page, f"{label}-05-citizen-dashboard")
    logout(page)

    # Administrator
    login(page, base, *DEMO_ADMIN)
    assert page.url.endswith("/complaints/admin/dashboard/")
    page.wait_for_selector("#chartStatus")
    shot(page, f"{label}-06-admin-dashboard")
    page.goto(base + f"/complaints/admin/all/?q={reference}")
    page.click(f"a.ref-link:has-text('{reference}')")
    page.wait_for_selector("#manage")
    page.select_option("#id_department", label="Electricity and Public Lighting")
    page.select_option("#id_status", "IN_PROGRESS")
    assert page.locator("#resolution-group").is_hidden()  # JS hides it unless resolving
    page.fill("#id_remarks", "Technician assigned for tomorrow.")
    page.click("#manage button[type=submit]")
    page.click("[data-confirm-ok]")  # Bootstrap confirmation dialog
    page.wait_for_load_state("networkidle")
    assert "In Progress" in page.inner_text(".page-header")

    page.select_option("#id_status", "RESOLVED")
    assert page.locator("#resolution-group").is_visible()
    page.fill("#id_resolution_details", "Bulb and fitting replaced; light working.")
    page.fill("#id_remarks", "Confirmed by night patrol.")
    page.click("#manage button[type=submit]")
    page.click("[data-confirm-ok]")
    page.wait_for_load_state("networkidle")
    assert "Bulb and fitting replaced" in page.inner_text("#resolution-details")
    shot(page, f"{label}-07-admin-resolved")

    page.goto(base + "/reports/")
    shot(page, f"{label}-08-reports")
    logout(page)

    # Citizen sees the updates
    login(page, base, email, "Browser-Pass-2026!")
    page.goto(base + f"/complaints/track/?ref={reference}")
    page.wait_for_selector("#history")
    text = page.inner_text("main")
    assert "Electricity and Public Lighting" in text
    assert "Technician assigned for tomorrow." in text
    assert "Bulb and fitting replaced; light working." in text
    shot(page, f"{label}-09-citizen-tracking")
    page.goto(base + "/complaints/dashboard/")
    assert page.inner_text("[data-stat=resolved]").strip() == "1"

    # No horizontal overflow on mobile
    if label == "android":
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 1, f"page scrolls horizontally by {overflow}px"

    assert not errors, f"Browser console errors: {errors}"
    page.context.close()


def test_mobile_navigation_menu(browser, live_server, seeded):
    errors: list[str] = []
    page = new_page(browser, ANDROID, errors)
    login(page, live_server.url, *DEMO_ADMIN)
    toggler = page.locator(".navbar-toggler")
    assert toggler.is_visible()
    toggler.click()
    page.click("#mainNav >> text=Departments")
    page.wait_for_url("**/departments/")
    shot(page, "android-10-departments")
    assert not errors
    page.context.close()
