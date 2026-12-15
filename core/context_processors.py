"""Values available in every template."""

from django.conf import settings


def site_context(request):
    ctx = {"site_name": settings.PSR_SITE_NAME, "site_tagline": settings.PSR_SITE_TAGLINE}
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        ctx["nav_items"] = user.policy.navigation()
        ctx["unread_notifications"] = user.notifications.filter(is_read=False).count()
    return ctx
