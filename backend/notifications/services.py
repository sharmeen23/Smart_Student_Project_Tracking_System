from typing import Iterable

from .emails import queue_notification_emails
from .models import Notification


def create_notification(*, recipient, category: str, title: str, message: str, link: str = ''):
    if recipient is None:
        return None
    notification = Notification.objects.create(
        recipient=recipient,
        category=category,
        title=title[:200],
        message=message,
        link=link[:255],
    )
    queue_notification_emails(recipients=[recipient], category=category, title=title, message=message, link=link)
    return notification


def notify_users(*, recipients: Iterable, category: str, title: str, message: str, link: str = ''):
    seen_ids = set()
    items = []
    for user in recipients:
        if user is None or not getattr(user, 'is_active', True):
            continue
        if user.pk in seen_ids:
            continue
        seen_ids.add(user.pk)
        items.append(
            Notification(
                recipient=user,
                category=category,
                title=title[:200],
                message=message,
                link=link[:255],
            )
        )
    if items:
        Notification.objects.bulk_create(items)
        queue_notification_emails(
            recipients=[item.recipient for item in items],
            category=category,
            title=title,
            message=message,
            link=link,
        )
    return len(items)
