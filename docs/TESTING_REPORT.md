# Testing Report

**Date:** 8 December 2026
**Environment:** Windows 11, Python 3.12 virtual environment, Django 5.2.20, pytest 9.2, pytest-django 4.14, Playwright 1.65 driving Microsoft Edge 158 (with Chrome 158 as a fallback)
**Command:** `pytest`
**Result:** **161 passed, 0 failed** (about 40 seconds, including the real-browser tests)

## 1. Test suites

| File | Tests | What it covers |
|---|---:|---|
| `tests/test_auth.py` | 54 | Registration (success, duplicate email, weak or mismatched password, required fields, role cannot be injected); login (valid, case-insensitive, invalid, inactive account, administrator redirect); POST-only logout; PBKDF2 hashing; hash not shown on pages; password change; profile cannot change role; role access matrix (each admin page × citizen = 403, admin = 200, anonymous = redirect); citizen deactivation; administrator cannot deactivate self; `create_admin` command |
| `tests/test_complaints.py` | 35 | Submission over HTTP; reference format; PENDING initial status; owner link; submission date; confirmation page; visible on both dashboards; each required field; minimum lengths; inactive category; citizen cannot set reference, status or department; service-level validation; SUBMITTED history; notification; sequential and unique references; database uniqueness; parsing; yearly sequence; collision retry; ownership (403 for other citizens, 404 on the other citizen's confirmation page, admin access, no manage panel for citizens, own-only lists, tracking reveals nothing, citizen cannot POST the manage form); search by reference, text, category, status and department; SQL-injection string; invalid date range |
| `tests/test_administration.py` | 29 | Department assignment with history; inactive department rejected; status change history (previous, new, administrator, time, remarks); IN_PROGRESS needs a department; RESOLVED needs details (service, form and database constraint); invalid and unknown transitions; re-open; citizen cannot use the workflow; citizen notified; history is immutable; manage view (success, 400 errors, disallowed status, remark only, no-change message, GET rejected); department create, duplicate name, edit, toggle, delete unused, protected delete; citizen blocked; category create, toggle and hidden when inactive |
| `tests/test_reports.py` | 21 | Status counts; resolution rate; empty database; by category (including empty categories); by department (including "Unassigned"); dashboard reflects database changes; chart JSON; status, category and department reports with totals; date filter; polymorphic report interface; abstract report cannot be instantiated; report page with a period; print page; CSV (single and all); JSON; unknown format or report gives 404; CSV formula-injection protection; exporters share an interface |
| `tests/test_oop.py` | 11 | Abstract classes cannot be instantiated; state registry and polymorphism; transition rules; proxy inheritance forces the role; role policy polymorphism; visibility by role; abstract base model inheritance; encapsulated activation; notifier injection and composite; in-app notifier; exception hierarchy |
| `tests/test_full_workflow.py` | 2 | **The complete 17-step workflow** over HTTP with real passwords and **CSRF enforcement**; requests without a CSRF token are rejected (403) |
| `tests/test_pages.py` | 6 | Public pages; home page sections; custom 404; `seed_demo` is idempotent (run twice, same counts, all three statuses present); **link crawler**: as an administrator and as a citizen, follows every internal link two levels deep from the dashboard and asserts every page returns 200 |
| `tests/test_browser.py` | 3 | **Real browser (Edge via Playwright)**: the full workflow at desktop size (1366×900) and at Android size (393×851, touch, mobile): register → logout → login → submit → reference shown → dashboard → logout → admin login → chart canvas → find by reference → assign + In Progress (resolution box hidden by JavaScript) → confirm dialog → resolve with details → reports → logout → citizen tracking shows department, remarks and resolution → dashboard "Resolved" counter = 1. Also asserts **no JavaScript console errors** and **no horizontal scrolling** on mobile. Separate test of the collapsed mobile navigation menu. |
| **Total** | **161** | |

## 2. The 17-step workflow (`test_complete_workflow`, also in `test_full_workflow_in_browser`)

| Step | Expected result | Actual result | Outcome |
|---|---|---|---|
| 1 Open homepage | 200, "Track your complaint" present | as expected | Pass |
| 2 Register citizen | 302 to dashboard, account created as CITIZEN | as expected | Pass |
| 3 Log in as citizen | 302 to `/complaints/dashboard/` | as expected | Pass |
| 4 Submit complaint | Saved, redirected to confirmation | as expected | Pass |
| 5 Verify reference | Matches `PSR-YYYY-NNNNN`, shown on page, status PENDING | as expected | Pass |
| 6 Citizen dashboard | Reference listed, pending = 1 | as expected | Pass |
| 7 Log out | Dashboard now redirects to login | as expected | Pass |
| 8 Log in as administrator | 302 to admin dashboard, pending count +1 | as expected | Pass |
| 9 Find complaint | Search by reference returns exactly that complaint | as expected | Pass |
| 10 Assign department | Department saved | as expected | Pass |
| 11 IN_PROGRESS | Status saved | as expected | Pass |
| 12 Remarks | Remarks stored in history | as expected | Pass |
| 13 Resolve | Status RESOLVED, `resolved_at` set | as expected | Pass |
| 14 Resolution details | Stored and displayed | as expected | Pass |
| 15 Citizen logs back in | Login succeeds | as expected | Pass |
| 16 Citizen sees updates | Department, both remarks, resolution details, history order RESOLVED → IN_PROGRESS | as expected | Pass |
| 17 Statistics changed | Admin: resolved = 1, pending = 0. Citizen: `{total 1, pending 0, in_progress 0, resolved 1}`; notification "resolved" | as expected | Pass |

## 3. Manual / runtime verification

| Check | Result |
|---|---|
| `python manage.py check` | No issues |
| `python manage.py migrate` on an empty database | Succeeds |
| `python manage.py seed_demo` run twice | Second run creates nothing new |
| `runserver`, then log in with curl (with CSRF token), submit a complaint, fetch static assets | Login 302, submission 302 to `PSR-2026-00010/submitted/`, CSS/fonts/Chart.js 200 |
| Stop the server process, then query the database again | Complaint `PSR-2026-00010` still present: **data persists across restarts** |
| Screenshots reviewed (`docs/screenshots/`) | Home, register, submit, confirmation, citizen dashboard, admin dashboard with charts, resolved complaint, reports, mobile tracking, mobile departments |
| `python manage.py check --deploy` | Only HTTPS-related warnings (HSTS, SSL redirect, secure cookies, DEBUG). These are expected for local HTTP and are configurable through environment variables. |

## 4. Bugs discovered and fixed

| # | Bug | Found by | Fix |
|---|---|---|---|
| 1 | The footer showed the citizen-only "Submit a complaint" link to administrators, which led to a 403 page | Link crawler (`test_all_links_on_pages_work[admin]`) | The footer now shows role-specific links (`templates/partials/footer.html`) |
| 2 | Chart data was encoded twice (`json.dumps` and then `json_script`), so the JavaScript received a string and the charts would not render | `test_chart_data_json_on_dashboard` | Pass the dictionary straight to `json_script` (`complaints/views.py`, `reports/views.py`) |
| 3 | In the complaint tables, the reference was plain text, not a link | Browser test (clicking the reference did nothing) | The reference is now a link to the complaint (`partials/complaint_table.html`) |
| 4 | Statistic cards stacked the icon above the number, because Bootstrap's `.card` sets a column layout | Screenshot review | `.stat-card { flex-direction: row }` |
| 5 | Admin navigation labels wrapped under their icons at about 1366px wide | Screenshot review | `white-space: nowrap`; the navbar collapses below the `xl` breakpoint |
| 6 | Table action buttons and badges wrapped onto two lines | Screenshot review | `nowrap` rules for buttons, badges and reference chips |
| 7 | In browser tests, the selector `form button[type=submit]` matched the hidden logout button in the navbar | Browser test | Test scoped to `main form` (test defect, not an application defect) |
| 8 | The demo administrator's name ended in "(Admin)", so the history showed "Administrator … (Admin)" | Screenshot review | Demo name changed |

All tests were re-run after each fix. The final run gave 161 passed.

## 5. Remaining limitations

- The Playwright-managed Chromium download failed because of an unstable network. The browser tests therefore use the installed Microsoft Edge or Google Chrome through Playwright's `channel` option. If neither browser is installed, the three browser tests are skipped, not failed.
- The supplied concept note `docs/FINAL PROJECT CONCEPT NOTE OOP1.docx` was not present in the workspace or the user's folders. Requirements were taken from the project brief, which restates the concept note's problem, objectives, features (categories, statuses, roles, reports) and expected outcomes.
- Email notifications use Django's console email backend: emails are printed to the server console, not delivered. The application uses in-app notifications.
- Reference numbers have 5-digit sequences per year (up to 99,999 complaints a year). Beyond that, ordering by reference string would need a numeric sequence column.
- SQLite suits a single-server demonstration. A busy multi-user deployment should use PostgreSQL. Only the `DATABASES` setting needs to change.
- No file or photo uploads for complaints; this was not in the requirements.
