"""
Registration of the Notification model in Django's built-in admin site.
"""

from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["recipient", "message", "is_read", "created_at"]
    list_filter = ["is_read"]
