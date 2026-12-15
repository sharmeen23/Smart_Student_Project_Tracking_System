import pytest
from django.core import mail
from django.db import transaction

from accounts.models import User, UserRole
from notifications.models import Notification, NotificationCategory
from notifications.services import create_notification, notify_users


@pytest.fixture(autouse=True)
def sync_notification_emails(settings):
    settings.NOTIFICATION_EMAILS_ASYNC = False
    settings.NOTIFICATION_EMAILS_ENABLED = True


def _user(email, role=UserRole.STUDENT, active=True, enrollment=None):
    return User.objects.create_user(
        email=email, password='Password123!', first_name=email.split('@')[0].title(), last_name='X',
        role=role, is_active=active, enrollment_number=enrollment,
    )


@pytest.mark.django_db
def test_notify_users_emails_each_active_recipient(django_capture_on_commit_callbacks):
    a = _user('alice@college.edu', enrollment='E1')
    b = _user('bob@college.edu', enrollment='E2')
    inactive = _user('gone@college.edu', enrollment='E3', active=False)

    with django_capture_on_commit_callbacks(execute=True):
        count = notify_users(
            recipients=[a, b, a, inactive],
            category=NotificationCategory.REGISTRATION,
            title='Registration approved',
            message='Your project "Tracker" was approved.',
            link='/student/project',
        )

    assert count == 2
    assert Notification.objects.count() == 2
    assert sorted(m.to[0] for m in mail.outbox) == ['alice@college.edu', 'bob@college.edu']
    msg = mail.outbox[0]
    assert msg.subject == '[CollegeTracker] Registration approved'
    assert 'Your project "Tracker" was approved.' in msg.body
    assert 'http://localhost:5173/student/project' in msg.body
    assert 'Registration' in msg.body


@pytest.mark.django_db
def test_create_notification_emails_recipient(django_capture_on_commit_callbacks):
    mentor = _user('mentor@college.edu', role=UserRole.MENTOR)
    with django_capture_on_commit_callbacks(execute=True):
        create_notification(
            recipient=mentor, category=NotificationCategory.MENTOR,
            title='New team assigned', message='You now mentor Team A.', link='/mentor/teams',
        )
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ['mentor@college.edu']


@pytest.mark.django_db
def test_no_email_when_transaction_rolls_back(django_capture_on_commit_callbacks):
    user = _user('carol@college.edu', enrollment='E4')
    with django_capture_on_commit_callbacks(execute=True):
        try:
            with transaction.atomic():
                notify_users(recipients=[user], category=NotificationCategory.GENERAL, title='T', message='M')
                raise RuntimeError('boom')
        except RuntimeError:
            pass
    assert len(mail.outbox) == 0


@pytest.mark.django_db
def test_notification_emails_can_be_disabled(settings, django_capture_on_commit_callbacks):
    settings.NOTIFICATION_EMAILS_ENABLED = False
    user = _user('dave@college.edu', enrollment='E5')
    with django_capture_on_commit_callbacks(execute=True):
        notify_users(recipients=[user], category=NotificationCategory.GENERAL, title='T', message='M')
    assert Notification.objects.count() == 1
    assert len(mail.outbox) == 0


@pytest.mark.django_db
def test_registration_approval_sends_notification_email(django_capture_on_commit_callbacks):
    """End-to-end: a real workflow action emails the affected students."""
    from datetime import timedelta

    from django.utils import timezone
    from rest_framework.test import APIClient

    from project_cycles.models import ProjectCycle
    from registrations.models import ProjectRegistration, RegistrationMember

    coord = _user('coord@college.edu', role=UserRole.COORDINATOR)
    leader = _user('leader@college.edu', enrollment='E10')
    mate = _user('mate@college.edu', enrollment='E11')
    now = timezone.now()
    cycle = ProjectCycle.objects.create(
        name='C', academic_year='2026-2027', semester='Spring',
        registration_start=now - timedelta(days=1), registration_end=now + timedelta(days=5),
        min_team_size=1, max_team_size=4, created_by=coord,
    )
    reg = ProjectRegistration.objects.create(
        cycle=cycle, leader=leader, title='Tracker', domain='AI', problem_statement='p', abstract='a',
        proposed_solution='s', tech_stack='Django', status='PENDING', submitted_at=now,
    )
    RegistrationMember.objects.create(registration=reg, student=leader, is_leader=True)
    RegistrationMember.objects.create(registration=reg, student=mate)

    client = APIClient()
    client.force_authenticate(user=coord)
    with django_capture_on_commit_callbacks(execute=True):
        res = client.post(f'/api/registrations/{reg.id}/approve/', {'comments': 'Good'}, format='json')
    assert res.status_code == 200, res.data
    recipients = {m.to[0] for m in mail.outbox}
    assert {'leader@college.edu', 'mate@college.edu'} <= recipients
