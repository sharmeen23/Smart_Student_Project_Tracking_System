"""Email copies of in-app notifications.

Emails are queued with transaction.on_commit, so nothing is sent if the surrounding
transaction rolls back, and are delivered on a background thread so a slow SMTP server
does not slow down the API request. Set NOTIFICATION_EMAILS_ENABLED=False to turn them off.
"""

import logging
import threading
from html import escape

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.db import transaction

from accounts.emails import _button, _frontend_url, _html_layout

from .models import NotificationCategory

logger = logging.getLogger(__name__)


def _build_message(*, email: str, name: str, category: str, title: str, message: str, link: str):
    category_label = NotificationCategory(category).label if category in NotificationCategory.values else 'General'
    url = _frontend_url(link if link.startswith('/') else '/notifications') if link else _frontend_url('/notifications')

    subject = f'[CollegeTracker] {title}'
    text_body = (
        f'Hello {name},\n\n'
        f'{title}\n\n'
        f'{message}\n\n'
        f'Open in CollegeTracker: {url}\n\n'
        f'Category: {category_label}\n'
    )
    html_body = _html_layout(
        title,
        f'<p style="font-size:14px;color:#334155;">Hello {escape(name)},</p>'
        f'<p style="display:inline-block;font-size:11px;font-weight:600;color:#1d4ed8;background:#eff6ff;'
        f'border:1px solid #bfdbfe;border-radius:999px;padding:3px 10px;margin:0 0 10px;">{escape(category_label)}</p>'
        f'<p style="font-size:14px;color:#334155;white-space:pre-line;">{escape(message)}</p>'
        f'{_button(url, "Open in CollegeTracker")}',
    )
    msg = EmailMultiAlternatives(subject, text_body, settings.DEFAULT_FROM_EMAIL, [email])
    msg.attach_alternative(html_body, 'text/html')
    return msg


def _deliver(messages):
    try:
        connection = get_connection(fail_silently=False)
        connection.send_messages(messages)
    except Exception:
        logger.exception('Failed to send %d notification email(s)', len(messages))


def queue_notification_emails(*, recipients, category: str, title: str, message: str, link: str = ''):
    """Email a notification to each recipient once the current transaction commits."""
    if not getattr(settings, 'NOTIFICATION_EMAILS_ENABLED', True):
        return

    # Read everything from the DB now; the sending thread must not touch the database.
    messages = [
        _build_message(
            email=user.email,
            name=user.first_name or user.email,
            category=category,
            title=title,
            message=message,
            link=link,
        )
        for user in recipients
        if user is not None and user.email and getattr(user, 'is_active', True)
    ]
    if not messages:
        return

    def _send():
        if getattr(settings, 'NOTIFICATION_EMAILS_ASYNC', True):
            threading.Thread(target=_deliver, args=(messages,), daemon=True).start()
        else:
            _deliver(messages)

    transaction.on_commit(_send)
