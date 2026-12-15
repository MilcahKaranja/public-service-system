"""
Form for creating and editing a department.

Inherits BootstrapFormMixin (shared styling) and ModelForm. clean_name()
rejects a name that already exists, ignoring upper/lower case and extra spaces.
"""

from django import forms

from core.forms import BootstrapFormMixin

from .models import Department


class DepartmentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Department
        fields = ["name", "description", "contact_email", "contact_phone", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        clash = Department.objects.filter(name__iexact=name).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("A department with this name already exists.")
        return name
