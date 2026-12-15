# User Guide

The application runs at <http://127.0.0.1:8000/> after `python manage.py runserver`. It works on desktop browsers and on phones: on small screens, open the menu with the ☰ button.

---

## Part A: Citizens

### 1. Register
1. On the home page click **Register** (top right) or **Create free account**.
2. Enter your full name, email address, an optional phone number, and a password twice.
   - Passwords need at least 8 characters. They cannot be all numbers, too common, or too similar to your name or email.
3. Click **Create account**. You are logged in and taken to your dashboard.

If the email is already registered, an error appears under the email field.

### 2. Log in and log out
- Click **Log in**, then enter your email and password. Email addresses are not case-sensitive.
- To log out, click your initials in the top-right corner, then **Log out**.

### 3. Your dashboard
The dashboard shows:
- the number of complaints you have submitted, and how many are pending, in progress and resolved
- your five most recent complaints
- a quick **Track a complaint** box and your resolution rate
- your latest updates (notifications) and a link to your profile

### 4. Submit a complaint
1. Click **New Complaint** in the menu, **Submit new complaint** on the dashboard, or a category tile on the home page (which preselects the category).
2. Fill in:
   - **Title:** a short summary (at least 5 characters)
   - **Category:** Roads, Sanitation, Water, Electricity or Other Public Services
   - **Location:** street, estate, landmark or ward
   - **Description:** what is wrong, since when, and who is affected (at least 15 characters)
3. Click **Submit complaint**.
4. A confirmation page shows your **reference number**, for example `PSR-2026-00011`. Keep it.

Your complaint starts with the status **Pending**.

### 5. Track your complaints
- **My Complaints** lists everything you submitted. You can search by reference, title or location, and filter by category, status or date.
- **Track** (or the box on the home page or dashboard): enter a reference to open that complaint. You can only open your own complaints.
- The complaint page shows:
  - a progress tracker (Pending → In Progress → Resolved)
  - the assigned department, submission date and last-updated date
  - the **status history**: every change, with date, time, the administrator responsible and their remarks
  - **Resolution details** once the complaint is resolved
- The 🔔 bell shows unread notifications. You are notified when your complaint is assigned, started or resolved.

### 6. Profile and password
- Click your initials, then **My profile**, to change your name, email or phone number.
- Click your initials, then **Change password**. Enter your current password and the new one twice.

---

## Part B: Administrators

Administrators log in on the same login page and land on the **Administration dashboard**. Administrator accounts cannot be created through registration. Use `python manage.py create_admin --email ... --name ...` instead.

### 1. Dashboard
- Cards with live totals: all, pending, in progress and resolved complaints.
- Shortcut cards: **Open & unassigned** complaints, **Registered citizens** and **Active departments**.
- A search bar across all complaints, with category, status and department filters.
- Charts: status distribution, complaints by category, complaints received over the last six months, and department workload.
- A table of the most recent complaints with a **Manage** button on each row.

### 2. Find and review complaints
Open **Complaints** in the menu.
- Quick filters: All, Pending, In progress, Resolved, Unassigned.
- Full filters: search text, category, status, department and date range.
- **Export CSV** downloads the complete complaint register.
- Click a reference, title or **Manage** to open a complaint.

### 3. Assign a department
1. On the complaint page, find the **Manage complaint** panel.
2. Choose the **Assigned department**. The category's default department is suggested. Only active departments are listed.
3. Optionally add **Administrative remarks**. Citizens can see them.
4. Click **Save changes** and confirm. An "Assigned to …" entry is added to the history and the citizen is notified.

### 4. Update the status
In the same panel, choose the new **Status**. Only valid next statuses are offered:

| From | Allowed next |
|---|---|
| Pending | In Progress (needs a department), Resolved |
| In Progress | Resolved, Pending |
| Resolved | In Progress (re-open) |

Add remarks if useful, then save. Each change records the previous status, the new status, you as the administrator responsible, the date and time, and your remarks.

### 5. Resolve a complaint
1. Choose the status **Resolved**. The **Resolution details** box appears.
2. Describe what was done. This is required.
3. Save and confirm. The citizen sees the resolution details and is notified.

### 6. Departments
Open **Departments** in the menu.
- **Add department:** name, description, contact email and phone, active flag.
- **Edit:** change the details.
- **Deactivate / Activate:** an inactive department cannot receive new assignments.
- **Delete:** only possible for a department with no complaints. Departments in use show "In use" and must be deactivated instead.

### 7. Categories
Under **Categories** you can add or edit a category, including its name, code, icon and default department, and activate or deactivate it. Inactive categories are hidden from the submission form.

### 8. Citizens
Under **Citizens** you can search registered citizens by name, email or phone and see their complaint counts. Open a citizen to see their details and complaints, and to **Deactivate** or **Activate** the account. A deactivated citizen cannot log in.

### 9. Reports
Open **Reports** in the menu.
1. Optionally choose a **From** and **To** date and click **Apply period**.
2. The page shows:
   - totals (received, pending, in progress, resolved)
   - charts by status, category and department
   - the **Complaints by Status**, **Complaints by Category** and **Complaints by Department** tables, with totals and resolution rates
3. **CSV** next to a table downloads that report. **Export all (CSV)** downloads every report plus the complaint register.
4. **Print view** opens a print-friendly page. Click **Print / Save as PDF**.

---

## Demonstration accounts (only after `python manage.py seed_demo`)

| Role | Email | Password |
|---|---|---|
| Administrator | admin@demo.local | DemoAdmin#2026 |
| Citizen | amina@demo.local | DemoCitizen#2026 |
| Citizen | brian@demo.local | DemoCitizen#2026 |
| Citizen | carol@demo.local | DemoCitizen#2026 |
