"""
Load demonstration data (safe to run many times).

    python manage.py seed_demo

* Reference data (departments, categories) is created with get_or_create, so
  re-running never duplicates it.
* Demo accounts are created only if missing.
* Demo complaints are created only when the demo citizens have none yet.

The demo passwords below are FOR LOCAL DEMONSTRATION ONLY. They are not used
by the application's configuration and never apply unless this command is run.
Use ``python manage.py create_admin`` to create real administrator accounts.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Administrator, Citizen
from complaints.models import Category, Complaint, ComplaintStatusHistory, Status
from complaints.services import ComplaintSubmissionService, ComplaintWorkflowService
from core.notifications import LogNotifier
from departments.models import Department

DEMO_ADMIN = {"email": "admin@demo.local", "full_name": "Grace Wanjiru", "password": "DemoAdmin#2026"}
DEMO_CITIZENS = [
    {"email": "amina@demo.local", "full_name": "Amina Otieno", "phone_number": "+254 700 111 222", "password": "DemoCitizen#2026"},
    {"email": "brian@demo.local", "full_name": "Brian Kiptoo", "phone_number": "+254 711 333 444", "password": "DemoCitizen#2026"},
    {"email": "carol@demo.local", "full_name": "Carol Njeri", "phone_number": "", "password": "DemoCitizen#2026"},
]

DEPARTMENTS = [
    ("Roads and Infrastructure", "Maintains roads, bridges, drainage and pedestrian walkways.", "roads@county.local"),
    ("Sanitation Department", "Garbage collection, street cleaning and waste management.", "sanitation@county.local"),
    ("Water Services", "Water supply, pipe repairs and sewer services.", "water@county.local"),
    ("Electricity and Public Lighting", "Streetlights, public electrical installations and outages.", "lighting@county.local"),
    ("General Public Services", "Markets, parks, public facilities and other services.", "services@county.local"),
]

CATEGORIES = [
    ("Roads", "roads", "Potholes, damaged roads, blocked drainage, broken walkways.", "cone-striped", "Roads and Infrastructure"),
    ("Sanitation", "sanitation", "Uncollected garbage, illegal dumping, dirty public areas.", "trash3", "Sanitation Department"),
    ("Water", "water", "Water supply interruptions, burst pipes, sewer leaks.", "droplet-half", "Water Services"),
    ("Electricity", "electricity", "Broken streetlights, exposed wires, public power faults.", "lightbulb", "Electricity and Public Lighting"),
    ("Other Public Services", "other", "Delayed services, public facilities and anything else.", "building", "General Public Services"),
]

# (citizen index, category code, title, location, description, final status, days ago)
COMPLAINTS = [
    (0, "sanitation", "Garbage not collected for two weeks", "Kilimani Estate, Block C",
     "The garbage bins at Block C have not been emptied for two weeks. The waste is overflowing onto the road and attracting stray dogs.", Status.RESOLVED, 75),
    (0, "electricity", "Broken streetlight near the bus stop", "Ngong Road, opposite Prestige Plaza",
     "The streetlight next to the bus stop has been off for over a month, making the area unsafe for pedestrians at night.", Status.IN_PROGRESS, 40),
    (0, "water", "No water supply for three days", "Umoja II, Phase 3",
     "Our area has had no water supply since Monday. No notice was given and residents are buying water from vendors.", Status.PENDING, 3),
    (1, "roads", "Large pothole causing accidents", "Thika Road service lane, near Roysambu",
     "A large pothole on the service lane has caused two motorbike accidents this week. It fills with water when it rains.", Status.RESOLVED, 120),
    (1, "roads", "Blocked drainage flooding the road", "Kasarani, Mwiki Road junction",
     "The drainage channel is blocked with soil and plastic, causing the road to flood every time it rains.", Status.IN_PROGRESS, 20),
    (1, "other", "Public toilet at the market closed", "Gikomba Market, Gate 2",
     "The public toilet at Gate 2 has been locked for weeks without explanation. Traders and customers have nowhere to go.", Status.PENDING, 8),
    (2, "water", "Burst pipe wasting water", "Langata Road, near Carnivore junction",
     "A main water pipe has burst and water has been flowing onto the road for two days. The road surface is getting damaged.", Status.RESOLVED, 55),
    (2, "sanitation", "Illegal dumping site behind school", "Kibera, Olympic Primary School",
     "People are dumping waste on the empty plot behind the school. The smell is affecting pupils and there is a fire risk.", Status.PENDING, 1),
    (2, "electricity", "Exposed electrical wires on pole", "Westlands, Mpaka Road",
     "There are exposed electrical wires hanging low from a pole near the shops. Children play in the area and it is dangerous.", Status.IN_PROGRESS, 12),
]

RESOLUTIONS = {
    "sanitation": "Garbage collected and bins replaced. Collection schedule restored to twice weekly.",
    "roads": "Pothole filled and the road section resurfaced by the maintenance crew.",
    "water": "Burst pipe replaced and water supply restored. Road surface cleaned.",
    "electricity": "Faulty fitting replaced and the streetlight is working again.",
    "other": "Facility reopened after repairs were completed.",
}


class Command(BaseCommand):
    help = "Create demonstration departments, categories, users and complaints (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--no-complaints", action="store_true", help="Only create reference data and users.")

    @transaction.atomic
    def handle(self, *args, **options):
        departments = self._departments()
        self._categories(departments)
        admin = self._admin()
        citizens = self._citizens()
        if not options["no_complaints"]:
            self._complaints(admin, citizens)
        self.stdout.write(self.style.SUCCESS("Demonstration data is ready."))
        self.stdout.write("  Demo administrator: %s / %s" % (DEMO_ADMIN["email"], DEMO_ADMIN["password"]))
        self.stdout.write("  Demo citizen:       %s / %s" % (DEMO_CITIZENS[0]["email"], DEMO_CITIZENS[0]["password"]))
        self.stdout.write(self.style.WARNING("  These credentials are for local demonstration only."))

    def _departments(self) -> dict[str, Department]:
        result = {}
        for name, description, email in DEPARTMENTS:
            dept, created = Department.objects.get_or_create(
                name=name, defaults={"description": description, "contact_email": email}
            )
            result[name] = dept
            if created:
                self.stdout.write(f"  + department {name}")
        return result

    def _categories(self, departments):
        for name, code, description, icon, dept_name in CATEGORIES:
            _, created = Category.objects.get_or_create(
                code=code,
                defaults={"name": name, "description": description, "icon": icon, "default_department": departments[dept_name]},
            )
            if created:
                self.stdout.write(f"  + category {name}")

    def _admin(self):
        admin = Administrator.objects.filter(email=DEMO_ADMIN["email"]).first()
        if admin is None:
            admin = Administrator.objects.create_superuser(
                email=DEMO_ADMIN["email"], full_name=DEMO_ADMIN["full_name"], password=DEMO_ADMIN["password"]
            )
            self.stdout.write(f"  + administrator {admin.email}")
        return admin

    def _citizens(self):
        citizens = []
        for data in DEMO_CITIZENS:
            citizen = Citizen.objects.filter(email=data["email"]).first()
            if citizen is None:
                citizen = Citizen.objects.create_user(
                    email=data["email"], full_name=data["full_name"], password=data["password"], phone_number=data["phone_number"]
                )
                self.stdout.write(f"  + citizen {citizen.email}")
            citizens.append(citizen)
        return citizens

    def _complaints(self, admin, citizens):
        if Complaint.objects.filter(citizen__in=citizens).exists():
            self.stdout.write("  = demo complaints already present, skipping")
            return
        notifier = LogNotifier()
        submit = ComplaintSubmissionService(notifier)
        workflow = ComplaintWorkflowService(notifier)
        now = timezone.now()
        for idx, code, title, location, description, final_status, days_ago in COMPLAINTS:
            category = Category.objects.get(code=code)
            complaint = submit.submit(
                citizens[idx], {"title": title, "description": description, "category": category, "location": location}
            )
            created = now - timedelta(days=days_ago, hours=3)
            if final_status in (Status.IN_PROGRESS, Status.RESOLVED):
                workflow.assign_department(complaint, category.default_department, admin, "Routed to the responsible department.")
                workflow.change_status(complaint, Status.IN_PROGRESS, admin, "Inspection team dispatched to the site.")
            if final_status == Status.RESOLVED:
                workflow.change_status(complaint, Status.RESOLVED, admin, "Work completed and verified.", RESOLUTIONS[code])
            # Spread the demo timeline over past days so charts show a trend.
            Complaint.objects.filter(pk=complaint.pk).update(created_at=created)
            history = list(ComplaintStatusHistory.objects.filter(complaint=complaint).order_by("id"))
            step = timedelta(days=max(days_ago, 1)) / (len(history) + 1)
            for i, entry in enumerate(history):
                ComplaintStatusHistory.objects.filter(pk=entry.pk).update(timestamp=created + step * i)
            if final_status == Status.RESOLVED:
                Complaint.objects.filter(pk=complaint.pk).update(resolved_at=created + step * len(history))
            self.stdout.write(f"  + complaint {complaint.reference} ({final_status})")
