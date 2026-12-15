"""
Registration of the Department model in Django's built-in admin site.
"""

from django.contrib import admin

from .models import Department


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["name", "is_active", "contact_email", "created_at"]
    list_filter = ["is_active"]
    search_fields = ["name"]
