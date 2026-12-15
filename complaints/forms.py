"""Complaint forms (all validated on the server)."""

from django import forms

from core.dates import filter_by_day_range
from core.forms import BootstrapFormMixin
from departments.models import Department

from .models import Category, Complaint, Status
from .states import ComplaintState


class ComplaintForm(BootstrapFormMixin, forms.ModelForm):
    """Citizen complaint submission. Reference, status and citizen are set by the service."""

    category = forms.ModelChoiceField(
        queryset=Category.objects.none(), empty_label="Select a category", label="Category"
    )

    class Meta:
        model = Complaint
        fields = ["title", "category", "location", "description"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Burst water pipe on Moi Avenue", "maxlength": 150}),
            "location": forms.TextInput(attrs={"placeholder": "Street, estate, landmark or ward"}),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Describe the problem, when it started and how it affects you."}
            ),
        }
        help_texts = {"location": "Be as specific as possible so the department can find the problem quickly."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.active()

    def clean_title(self):
        title = " ".join(self.cleaned_data["title"].split())
        if len(title) < 5:
            raise forms.ValidationError("The title must be at least 5 characters long.")
        return title

    def clean_description(self):
        text = self.cleaned_data["description"].strip()
        if len(text) < 15:
            raise forms.ValidationError("Please describe the problem in at least 15 characters.")
        return text

    def clean_location(self):
        location = " ".join(self.cleaned_data["location"].split())
        if len(location) < 3:
            raise forms.ValidationError("Please provide the physical location of the problem.")
        return location


class ComplaintFilterForm(BootstrapFormMixin, forms.Form):
    """GET filters used on complaint lists (citizen and administrator)."""

    q = forms.CharField(required=False, label="Search", widget=forms.TextInput(attrs={"placeholder": "Reference, title or location"}))
    category = forms.ModelChoiceField(queryset=Category.objects.all(), required=False, empty_label="All categories")
    status = forms.ChoiceField(choices=[("", "All statuses")] + list(Status.choices), required=False)
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False, empty_label="All departments")
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}), label="From")
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}), label="To")

    def __init__(self, *args, include_department: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.pop("required", None)
        if not include_department:
            del self.fields["department"]

    def clean(self):
        cleaned = super().clean()
        d1, d2 = cleaned.get("date_from"), cleaned.get("date_to")
        if d1 and d2 and d1 > d2:
            self.add_error("date_to", "The end date must be after the start date.")
        return cleaned

    def apply(self, queryset):
        """Return ``queryset`` narrowed by the valid filters."""
        if not self.is_valid():
            return queryset
        data = self.cleaned_data
        queryset = queryset.search(data.get("q"))
        if data.get("category"):
            queryset = queryset.filter(category=data["category"])
        if data.get("status"):
            queryset = queryset.filter(status=data["status"])
        if data.get("department"):
            queryset = queryset.filter(department=data["department"])
        return filter_by_day_range(queryset, "created_at", data.get("date_from"), data.get("date_to"))

    @property
    def active_filter_count(self) -> int:
        if not self.is_bound or not self.is_valid():
            return 0
        return sum(1 for v in self.cleaned_data.values() if v)


class ComplaintManageForm(BootstrapFormMixin, forms.Form):
    """Administrator form: assign department, change status, remarks, resolution."""

    department = forms.ModelChoiceField(
        queryset=Department.objects.none(), required=False, empty_label="Not assigned", label="Assigned department"
    )
    status = forms.ChoiceField(choices=Status.choices, label="Status")
    remarks = forms.CharField(
        required=False,
        label="Administrative remarks",
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Visible to the citizen in the complaint history."}),
    )
    resolution_details = forms.CharField(
        required=False,
        label="Resolution details",
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Required when the status is Resolved."}),
    )

    def __init__(self, *args, complaint: Complaint, **kwargs):
        self.complaint = complaint
        initial = kwargs.setdefault("initial", {})
        initial.setdefault("department", complaint.department_id or (complaint.category.default_department_id if complaint.category.default_department and complaint.category.default_department.is_active else None))
        initial.setdefault("status", complaint.status)
        initial.setdefault("resolution_details", complaint.resolution_details)
        super().__init__(*args, **kwargs)
        depts = Department.objects.active()
        if complaint.department_id:
            depts = Department.objects.filter(pk=complaint.department_id) | depts
        self.fields["department"].queryset = depts.distinct().order_by("name")
        allowed = {complaint.status, *complaint.allowed_next_statuses}
        self.fields["status"].choices = [(v, l) for v, l in Status.choices if v in allowed]

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("status")
        department = cleaned.get("department")
        if department is not None and not department.is_active and department.pk != self.complaint.department_id:
            self.add_error("department", "This department is inactive.")
        if status and status != self.complaint.status and not self.complaint.can_transition_to(status):
            self.add_error("status", "That status change is not allowed.")
        if status == Status.RESOLVED and not (cleaned.get("resolution_details") or "").strip():
            self.add_error("resolution_details", "Resolution details are required to resolve a complaint.")
        if status == Status.IN_PROGRESS and department is None:
            self.add_error("department", "Assign a department before marking the complaint as in progress.")
        return cleaned


class CategoryForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "code", "description", "icon", "default_department", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["default_department"].queryset = Department.objects.active()
        self.fields["default_department"].required = False


def status_choices_with_state():
    """(code, state) pairs used by templates for legends."""
    return [(s.code, s) for s in ComplaintState.all_states()]
