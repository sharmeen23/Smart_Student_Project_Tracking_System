"""Transactional emails: account credentials, invitations and password reset.

All senders return True when the email was handed to the mail backend and False
when sending failed, so callers can report delivery status without crashing the request.
"""

import logging
from html import escape

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

from .models import UserRole

logger = logging.getLogger(__name__)

ROLE_DETAILS = {
    UserRole.ADMIN: {
        'title': 'Administrator',
        'home': '/admin',
        'duties': [
            'Create and manage Admin, Coordinator, Mentor and Student accounts',
            'Send and manage invitation links',
            'Monitor platform-wide user statistics',
        ],
    },
    UserRole.COORDINATOR: {
        'title': 'Project Coordinator',
        'home': '/coordinator',
        'duties': [
            'Create and manage project cycles and milestones',
            'Review and approve team registrations',
            'Assign mentors to teams and define evaluation criteria',
            'Generate cycle, team, mentor and student reports',
        ],
    },
    UserRole.MENTOR: {
        'title': 'Mentor',
        'home': '/mentor',
        'duties': [
            'View the teams assigned to you',
            'Review milestone submissions and give feedback',
            'Evaluate teams and individual students',
        ],
    },
    UserRole.STUDENT: {
        'title': 'Student',
        'home': '/student',
        'duties': [
            'Register your team for an open project cycle',
            'Track milestones and upload submissions',
            'View mentor feedback and your marks',
        ],
    },
}


def _frontend_url(path: str = '') -> str:
    base = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    return f'{base}{path}'


def _role_info(role: str) -> dict:
    return ROLE_DETAILS.get(role, ROLE_DETAILS[UserRole.STUDENT])


def _html_layout(heading: str, body_html: str) -> str:
    return f"""\
<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:Segoe UI,Arial,sans-serif;color:#0f172a;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f1f5f9;padding:32px 12px;">
    <tr><td align="center">
      <table role="presentation" width="560" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:14px;border:1px solid #e2e8f0;">
        <tr><td style="background:#2563eb;border-radius:14px 14px 0 0;padding:20px 28px;color:#ffffff;">
          <div style="font-size:18px;font-weight:700;">CollegeTracker</div>
          <div style="font-size:12px;opacity:.85;">College Project Tracking &amp; Mentor Management</div>
        </td></tr>
        <tr><td style="padding:28px;">
          <h2 style="margin:0 0 16px;font-size:18px;">{escape(heading)}</h2>
          {body_html}
        </td></tr>
        <tr><td style="padding:16px 28px;border-top:1px solid #e2e8f0;font-size:11px;color:#94a3b8;">
          This is an automated message from CollegeTracker. Please do not reply to this email.
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""


def _button(url: str, label: str) -> str:
    return (
        f'<p style="margin:24px 0;"><a href="{escape(url)}" '
        'style="background:#2563eb;color:#ffffff;text-decoration:none;padding:11px 22px;'
        f'border-radius:10px;font-weight:600;font-size:14px;display:inline-block;">{escape(label)}</a></p>'
        f'<p style="font-size:12px;color:#64748b;">If the button does not work, copy this link into your browser:<br>'
        f'<a href="{escape(url)}" style="color:#2563eb;word-break:break-all;">{escape(url)}</a></p>'
    )


def _duties_html(duties) -> str:
    items = ''.join(f'<li style="margin:4px 0;">{escape(d)}</li>' for d in duties)
    return f'<ul style="font-size:14px;color:#334155;padding-left:20px;">{items}</ul>'


def _send(subject: str, to_email: str, text_body: str, html_body: str) -> bool:
    try:
        message = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to_email],
        )
        message.attach_alternative(html_body, 'text/html')
        message.send(fail_silently=False)
        return True
    except Exception:  # SMTP auth/network errors must not break the API request
        logger.exception('Failed to send email "%s" to %s', subject, to_email)
        return False


def send_account_credentials_email(user, raw_password: str) -> bool:
    """Email login credentials to a user an admin has just registered."""
    info = _role_info(user.role)
    login_url = _frontend_url('/login')
    name = user.first_name or user.email

    extra_rows = ''
    extra_text = ''
    if user.role == UserRole.STUDENT and user.enrollment_number:
        extra_rows += f'<tr><td style="padding:4px 0;color:#64748b;">Enrollment No.</td><td style="padding:4px 0;font-weight:600;">{escape(user.enrollment_number)}</td></tr>'
        extra_text += f'Enrollment No.: {user.enrollment_number}\n'
    if user.department:
        extra_rows += f'<tr><td style="padding:4px 0;color:#64748b;">Department</td><td style="padding:4px 0;font-weight:600;">{escape(user.department)}</td></tr>'
        extra_text += f'Department: {user.department}\n'

    subject = f'Your CollegeTracker {info["title"]} account is ready'
    text_body = (
        f'Hello {name},\n\n'
        f'An administrator has created your CollegeTracker account with the role: {info["title"]}.\n\n'
        f'Login URL: {login_url}\n'
        f'Email: {user.email}\n'
        f'Password: {raw_password}\n'
        f'Role: {info["title"]}\n'
        f'{extra_text}\n'
        'As a ' + info['title'] + ' you can:\n'
        + ''.join(f'  - {d}\n' for d in info['duties'])
        + '\nFor your security, please change this password after your first login '
        '(Profile -> Change Password).\n'
    )
    html_body = _html_layout(
        f'Welcome, {name}!',
        f'<p style="font-size:14px;color:#334155;">An administrator has created your CollegeTracker account '
        f'with the role <strong>{escape(info["title"])}</strong>. Use the credentials below to sign in.</p>'
        '<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;font-size:14px;'
        'background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:14px 18px;margin:16px 0;">'
        f'<tr><td style="padding:4px 0;color:#64748b;width:140px;">Email</td><td style="padding:4px 0;font-weight:600;">{escape(user.email)}</td></tr>'
        f'<tr><td style="padding:4px 0;color:#64748b;">Password</td><td style="padding:4px 0;font-weight:600;font-family:Consolas,monospace;">{escape(raw_password)}</td></tr>'
        f'<tr><td style="padding:4px 0;color:#64748b;">Role</td><td style="padding:4px 0;font-weight:600;">{escape(info["title"])}</td></tr>'
        f'{extra_rows}</table>'
        f'<p style="font-size:14px;color:#334155;margin-bottom:4px;">As a {escape(info["title"])} you can:</p>'
        f'{_duties_html(info["duties"])}'
        f'{_button(login_url, "Sign in to CollegeTracker")}'
        '<p style="font-size:12px;color:#b45309;background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:10px;">'
        'For your security, change this password after your first login (Profile &rarr; Change Password).</p>',
    )
    return _send(subject, user.email, text_body, html_body)


def send_invitation_email(invitation, invite_url: str) -> bool:
    """Email a single-use invitation link so the invitee can set their own password."""
    info = _role_info(invitation.role)
    name = invitation.first_name or invitation.email
    hours = getattr(settings, 'INVITATION_EXPIRY_HOURS', 72)

    subject = f'You are invited to join CollegeTracker as {info["title"]}'
    text_body = (
        f'Hello {name},\n\n'
        f'You have been invited to join CollegeTracker as a {info["title"]}.\n'
        f'Open the link below to set your password and activate your account:\n\n'
        f'{invite_url}\n\n'
        f'This link can be used once and expires in {hours} hours.\n'
    )
    html_body = _html_layout(
        f'Hello {name},',
        f'<p style="font-size:14px;color:#334155;">You have been invited to join CollegeTracker as a '
        f'<strong>{escape(info["title"])}</strong>. Click the button below to set your password and activate your account.</p>'
        f'{_duties_html(info["duties"])}'
        f'{_button(invite_url, "Accept Invitation")}'
        f'<p style="font-size:12px;color:#64748b;">This link can be used once and expires in {hours} hours.</p>',
    )
    return _send(subject, invitation.email, text_body, html_body)


def send_password_reset_email(user, reset_url: str) -> bool:
    """Email a password reset link."""
    name = user.first_name or user.email
    minutes = max(1, getattr(settings, 'PASSWORD_RESET_TIMEOUT', 3600) // 60)

    subject = 'Reset your CollegeTracker password'
    text_body = (
        f'Hello {name},\n\n'
        'We received a request to reset the password for your CollegeTracker account.\n'
        f'Open the link below to choose a new password (valid for {minutes} minutes):\n\n'
        f'{reset_url}\n\n'
        'If you did not request this, you can safely ignore this email. Your password will not change.\n'
    )
    html_body = _html_layout(
        'Reset your password',
        f'<p style="font-size:14px;color:#334155;">Hello {escape(name)}, we received a request to reset the password '
        'for your CollegeTracker account.</p>'
        f'{_button(reset_url, "Choose a new password")}'
        f'<p style="font-size:12px;color:#64748b;">This link is valid for {minutes} minutes and can be used only once. '
        'If you did not request a reset, ignore this email &mdash; your password will not change.</p>',
    )
    return _send(subject, user.email, text_body, html_body)
