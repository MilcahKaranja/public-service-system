"""Account forms with server-side validation."""

from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm

from core.forms import BootstrapFormMixin

from .models import User, phone_validator
from .services import AccountService


class CitizenRegistrationForm(BootstrapFormMixin, forms.Form):
    """Registration form. There is deliberately no 'role' field."""

    full_name = forms.CharField(max_length=150, label="Full name")
    email = forms.EmailField(label="Email address")
    phone_number = forms.CharField(max_length=20, required=False, label="Phone number (optional)", validators=[phone_validator])
    password1 = forms.CharField(label="Password", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(label="Confirm password", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name) < 3:
            raise forms.ValidationError("Please enter your full name.")
        return name

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if AccountService.email_in_use(email):
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "The two passwords do not match.")
        if p1:
            probe = User(email=cleaned.get("email", ""), full_name=cleaned.get("full_name", ""))
            try:
                password_validation.validate_password(p1, probe)
            except forms.ValidationError as error:
                self.add_error("password1", error)
        return cleaned


class EmailAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    username = forms.EmailField(label="Email address", widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}))

    error_messages = {
        "invalid_login": "Invalid email or password. Please try again.",
        "inactive": "This account has been deactivated. Please contact the administrator.",
    }


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    """Fields a user may change about themselves. Role and status are excluded."""

    class Meta:
        model = User
        fields = ["full_name", "email", "phone_number"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if AccountService.email_in_use(email, exclude_pk=self.instance.pk):
            raise forms.ValidationError("Another account already uses this email address.")
        return email


class StyledPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    pass
