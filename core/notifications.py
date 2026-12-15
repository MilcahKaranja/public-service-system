"""
Notification channels.

``Notifier`` is an abstract interface (Python ABC). Each concrete channel
implements ``send`` differently - one stores an in-app notification, one
writes an email through Django's configured backend (the console in this
project), one writes to the application log. ``CompositeNotifier`` treats a
list of notifiers as one notifier. The complaint services only ever call
``notifier.send(...)`` and never need to know which channels exist
(abstraction + polymorphism).
"""

import logging
from abc import ABC, abstractmethod

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger("psr.notifications")


class Notifier(ABC):
    """Common interface for every notification channel."""

    channel_name: str = "abstract"

    @abstractmethod
    def send(self, recipient, message: str, complaint=None) -> None:
        """Deliver ``message`` to ``recipient`` about an optional ``complaint``."""

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} channel={self.channel_name}>"


class InAppNotifier(Notifier):
    """Stores a Notification row that is shown in the user's dashboard."""

    channel_name = "in-app"

    def send(self, recipient, message: str, complaint=None) -> None:
        from core.models import Notification

        Notification.objects.create(recipient=recipient, message=message[:255], complaint=complaint)


class EmailNotifier(Notifier):
    """Sends an email via Django's email backend (console backend locally)."""

    channel_name = "email"

    def send(self, recipient, message: str, complaint=None) -> None:
        if not recipient.email:
            return
        subject = f"[{settings.PSR_SITE_NAME}] Complaint update"
        if complaint is not None:
            subject = f"[{settings.PSR_SITE_NAME}] Update on {complaint.reference}"
        try:
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [recipient.email], fail_silently=False)
        except Exception:  # an email failure must never break the complaint workflow
            logger.exception("Email notification to %s failed", recipient.pk)


class LogNotifier(Notifier):
    """Writes the notification to the application log (useful for auditing)."""

    channel_name = "log"

    def send(self, recipient, message: str, complaint=None) -> None:
        ref = complaint.reference if complaint is not None else "-"
        logger.info("notify user=%s complaint=%s message=%s", recipient.pk, ref, message)


class CompositeNotifier(Notifier):
    """Fans a single notification out to several channels."""

    channel_name = "composite"

    def __init__(self, notifiers: list[Notifier] | None = None):
        self._notifiers: list[Notifier] = list(notifiers or [])

    def add(self, notifier: Notifier) -> "CompositeNotifier":
        self._notifiers.append(notifier)
        return self

    @property
    def channels(self) -> list[str]:
        return [n.channel_name for n in self._notifiers]

    def send(self, recipient, message: str, complaint=None) -> None:
        for notifier in self._notifiers:
            notifier.send(recipient, message, complaint)


def default_notifier() -> Notifier:
    """The notifier used by the application: in-app notifications plus a log entry."""
    return CompositeNotifier([InAppNotifier(), LogNotifier()])
