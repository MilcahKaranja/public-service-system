"""
URL routes of the accounts app (mounted at /accounts/).

Public: register, login. Any logged-in user: logout, profile, password.
Administrators only: the citizen management pages.
"""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    # Public
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", views.SignInView.as_view(), name="login"),
    # Any logged-in user
    path("logout/", views.SignOutView.as_view(), name="logout"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("password/", views.PasswordChangeView.as_view(), name="password_change"),
    # Administrators only: manage citizen accounts
    path("citizens/", views.CitizenListView.as_view(), name="citizen_list"),
    path("citizens/<int:pk>/", views.CitizenDetailView.as_view(), name="citizen_detail"),
    path("citizens/<int:pk>/toggle/", views.CitizenToggleActiveView.as_view(), name="citizen_toggle"),
]
