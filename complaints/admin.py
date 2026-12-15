"""
Registration of complaint models in Django's built-in admin site (/django-admin/).

The everyday workflow happens in the app's own pages; this is a back-office
view. Status history is shown read-only so it stays an audit trail.
"""

from django.contrib import admin

from .models import Category, Complaint, ComplaintStatusHistory


class HistoryInline(admin.TabularInline):
    model = ComplaintStatusHistory
    extra = 0
    can_delete = False
    readonly_fields = ["event", "previous_status", "new_status", "remarks", "updated_by", "timestamp"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ["reference", "title", "category", "department", "status", "created_at"]
    list_filter = ["status", "category", "department"]
    search_fields = ["reference", "title", "location"]
    readonly_fields = ["reference", "citizen", "status", "created_at", "updated_at", "resolved_at"]
    inlines = [HistoryInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "code", "is_active", "default_department"]
    prepopulated_fields = {"code": ("name",)}
