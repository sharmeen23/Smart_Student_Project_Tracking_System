from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import Invitation, User, UserRole


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        email='admin@college.edu',
        password='StrongPassword123!',
        first_name='Admin',
        last_name='User',
        role=UserRole.ADMIN,
    )


@pytest.fixture
def student_user(db):
    return User.objects.create_user(
        email='student1@college.edu',
        password='StrongPassword123!',
        first_name='Riya',
        last_name='Singh',
        role=UserRole.STUDENT,
        enrollment_number='ENR2026001',
        department='CSE',
        is_verified=True,
    )


@pytest.mark.django_db
def test_admin_login_and_me(api_client, admin_user):
    res = api_client.post('/api/auth/login/', {
        'email': 'admin@college.edu',
        'password': 'StrongPassword123!',
    }, format='json')
    assert res.status_code == 200
    assert 'access' in res.data
    assert res.data['user']['role'] == 'ADMIN'

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
    me_res = api_client.get('/api/auth/me/')
    assert me_res.status_code == 200
    assert me_res.data['email'] == 'admin@college.edu'


@pytest.mark.django_db
def test_non_admin_cannot_access_admin_endpoints(api_client, student_user):
    api_client.force_authenticate(user=student_user)
    assert api_client.get('/api/accounts/users/').status_code == 403
    assert api_client.get('/api/accounts/invitations/').status_code == 403
    assert api_client.get('/api/accounts/stats/').status_code == 403


@pytest.mark.django_db
def test_invitation_lifecycle_single_use_and_expiry(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)

    # Create student invitation
    invite_res = api_client.post('/api/accounts/invitations/', {
        'email': 'newstudent@college.edu',
        'first_name': 'Aarav',
        'last_name': 'Sharma',
        'role': 'STUDENT',
        'enrollment_number': 'ENR2026999',
        'department': 'CSE',
    }, format='json')
    assert invite_res.status_code == 201
    token = invite_res.data['token']
    inv_id = invite_res.data['id']

    # Public verify works
    anon_client = APIClient()
    verify_res = anon_client.get(f'/api/auth/invitations/verify/?token={token}')
    assert verify_res.status_code == 200
    assert verify_res.data['email'] == 'newstudent@college.edu'
    assert verify_res.data['role'] == 'STUDENT'

    # Accept invitation creates active user and consumes token
    accept_res = anon_client.post('/api/auth/invitations/accept/', {
        'token': token,
        'password': 'StudentPass987!',
        'confirm_password': 'StudentPass987!',
    }, format='json')
    assert accept_res.status_code == 201
    assert User.objects.filter(email='newstudent@college.edu', is_active=True, role='STUDENT').exists()

    # Reusing the same token fails (single-use)
    reuse_res = anon_client.post('/api/auth/invitations/accept/', {
        'token': token,
        'password': 'StudentPass987!',
        'confirm_password': 'StudentPass987!',
    }, format='json')
    assert reuse_res.status_code == 400

    # Student can log in with newly created password
    login_res = anon_client.post('/api/auth/login/', {
        'email': 'newstudent@college.edu',
        'password': 'StudentPass987!',
    }, format='json')
    assert login_res.status_code == 200

    # Resending a used invitation fails
    resend_used = api_client.post(f'/api/accounts/invitations/{inv_id}/resend/')
    assert resend_used.status_code == 400


@pytest.mark.django_db
def test_expired_and_resent_invitation(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    res = api_client.post('/api/accounts/invitations/', {
        'email': 'mentor1@college.edu',
        'first_name': 'Dr',
        'last_name': 'Mehta',
        'role': 'MENTOR',
        'department': 'AI & ML',
    }, format='json')
    assert res.status_code == 201
    inv_id = res.data['id']
    old_token = res.data['token']

    # Expire it manually
    inv = Invitation.objects.get(pk=inv_id)
    inv.expires_at = timezone.now() - timedelta(hours=1)
    inv.save(update_fields=['expires_at'])

    anon_client = APIClient()
    assert anon_client.get(f'/api/auth/invitations/verify/?token={old_token}').status_code == 400

    # Resend creates a fresh valid token and invalidates old token
    resend_res = api_client.post(f'/api/accounts/invitations/{inv_id}/resend/')
    assert resend_res.status_code == 200
    new_token = resend_res.data['token']
    assert new_token != old_token
    assert anon_client.get(f'/api/auth/invitations/verify/?token={old_token}').status_code == 400
    assert anon_client.get(f'/api/auth/invitations/verify/?token={new_token}').status_code == 200


@pytest.mark.django_db
def test_admin_toggle_active_and_prevent_self_deactivation(api_client, admin_user, student_user):
    api_client.force_authenticate(user=admin_user)

    # Cannot deactivate self
    self_res = api_client.post(f'/api/accounts/users/{admin_user.id}/toggle-active/')
    assert self_res.status_code == 400

    # Can deactivate student
    toggle_res = api_client.post(f'/api/accounts/users/{student_user.id}/toggle-active/')
    assert toggle_res.status_code == 200
    assert toggle_res.data['is_active'] is False

    # Deactivated student cannot log in
    anon_client = APIClient()
    login_res = anon_client.post('/api/auth/login/', {
        'email': 'student1@college.edu',
        'password': 'StrongPassword123!',
    }, format='json')
    assert login_res.status_code in (400, 401)


# ---------------------------------------------------------------------------
# Credential emails & forgot password
# ---------------------------------------------------------------------------

from django.core import mail  # noqa: E402
from urllib.parse import parse_qs, urlparse  # noqa: E402


@pytest.mark.django_db
def test_admin_created_user_receives_credentials_email(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    res = api_client.post('/api/accounts/users/', {
        'email': 'Mentor.New@College.edu',
        'first_name': 'Neha',
        'last_name': 'Verma',
        'role': 'MENTOR',
        'department': 'CSE',
        'password': 'MentorPass#2026',
    }, format='json')
    assert res.status_code == 201, res.data
    assert res.data['email_sent'] is True
    assert 'generated_password' not in res.data

    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.to == ['mentor.new@college.edu']
    assert 'Mentor' in msg.subject
    assert 'MentorPass#2026' in msg.body
    assert '/login' in msg.body

    # The emailed credentials actually work
    api_client.force_authenticate(user=None)
    login = api_client.post('/api/auth/login/', {
        'email': 'mentor.new@college.edu', 'password': 'MentorPass#2026',
    }, format='json')
    assert login.status_code == 200
    assert login.data['user']['role'] == 'MENTOR'


@pytest.mark.django_db
def test_admin_create_user_auto_generates_password(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    res = api_client.post('/api/accounts/users/', {
        'email': 'stud.auto@college.edu',
        'first_name': 'Aman',
        'last_name': 'Gupta',
        'role': 'STUDENT',
        'enrollment_number': 'enr777',
        'password': '',
    }, format='json')
    assert res.status_code == 201, res.data
    assert len(mail.outbox) == 1
    body = mail.outbox[0].body
    assert 'ENR777' in body
    password = [line for line in body.splitlines() if line.startswith('Password: ')][0].split(': ', 1)[1]
    user = User.objects.get(email='stud.auto@college.edu')
    assert user.check_password(password)


@pytest.mark.django_db
def test_invitation_is_emailed(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    res = api_client.post('/api/accounts/invitations/', {
        'email': 'coord.invite@college.edu', 'role': 'COORDINATOR', 'first_name': 'Ravi',
    }, format='json')
    assert res.status_code == 201
    assert res.data['email_sent'] is True
    assert len(mail.outbox) == 1
    assert res.data['invite_url'] in mail.outbox[0].body


@pytest.mark.django_db
def test_forgot_password_full_flow(api_client, student_user):
    res = api_client.post('/api/auth/password-reset/', {'email': 'STUDENT1@college.edu'}, format='json')
    assert res.status_code == 200
    assert len(mail.outbox) == 1

    link = [w for w in mail.outbox[0].body.split() if '/reset-password?' in w][0]
    params = parse_qs(urlparse(link).query)
    uid, token = params['uid'][0], params['token'][0]

    assert api_client.get('/api/auth/password-reset/validate/', {'uid': uid, 'token': token}).status_code == 200

    res = api_client.post('/api/auth/password-reset/confirm/', {
        'uid': uid, 'token': token, 'new_password': 'BrandNewPass#99', 'confirm_password': 'BrandNewPass#99',
    }, format='json')
    assert res.status_code == 200, res.data

    student_user.refresh_from_db()
    assert student_user.check_password('BrandNewPass#99')

    # Link is single-use
    reuse = api_client.post('/api/auth/password-reset/confirm/', {
        'uid': uid, 'token': token, 'new_password': 'AnotherPass#77', 'confirm_password': 'AnotherPass#77',
    }, format='json')
    assert reuse.status_code == 400


@pytest.mark.django_db
def test_forgot_password_unknown_email_does_not_leak(api_client):
    res = api_client.post('/api/auth/password-reset/', {'email': 'nobody@college.edu'}, format='json')
    assert res.status_code == 200
    assert len(mail.outbox) == 0


@pytest.mark.django_db
def test_reset_password_rejects_bad_token(api_client, student_user):
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    uid = urlsafe_base64_encode(force_bytes(student_user.pk))
    res = api_client.post('/api/auth/password-reset/confirm/', {
        'uid': uid, 'token': 'bad-token', 'new_password': 'BrandNewPass#99', 'confirm_password': 'BrandNewPass#99',
    }, format='json')
    assert res.status_code == 400


@pytest.mark.django_db
def test_django_admin_add_user_emails_credentials(admin_user):
    from django.test import Client

    client = Client()
    client.force_login(admin_user)
    res = client.post('/admin/accounts/user/add/', {
        'email': 'django.admin.made@college.edu',
        'first_name': 'Kiran',
        'last_name': 'Rao',
        'role': 'COORDINATOR',
        'enrollment_number': '',
        'department': 'IT',
        'password1': 'CoordPass#2026',
        'password2': 'CoordPass#2026',
        'usable_password': 'true',
        'send_credentials_email': 'on',
    })
    assert res.status_code == 302, res.content.decode()[:2000]
    user = User.objects.get(email='django.admin.made@college.edu')
    assert user.check_password('CoordPass#2026')
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ['django.admin.made@college.edu']
    assert 'CoordPass#2026' in mail.outbox[0].body


# ---------------------------------------------------------------------------
# Admin user management: edit, delete, password reset
# ---------------------------------------------------------------------------

@pytest.mark.django_db
def test_admin_edits_user_details_and_role(api_client, admin_user, student_user):
    api_client.force_authenticate(user=admin_user)
    res = api_client.patch(f'/api/accounts/users/{student_user.id}/', {
        'first_name': 'Riya K', 'email': 'NEW.Riya@college.edu', 'department': 'IT',
    }, format='json')
    assert res.status_code == 200, res.data
    assert res.data['full_name'] == 'Riya K Singh'
    assert res.data['email'] == 'new.riya@college.edu'

    # Student -> Mentor clears enrollment number
    res = api_client.patch(f'/api/accounts/users/{student_user.id}/', {'role': 'MENTOR'}, format='json')
    assert res.status_code == 200
    assert res.data['role'] == 'MENTOR'
    assert res.data['enrollment_number'] is None

    # Mentor -> Student without enrollment is rejected
    res = api_client.patch(f'/api/accounts/users/{student_user.id}/', {'role': 'STUDENT'}, format='json')
    assert res.status_code == 400
    assert 'enrollment_number' in res.data


@pytest.mark.django_db
def test_admin_edit_rejects_duplicate_email(api_client, admin_user, student_user):
    api_client.force_authenticate(user=admin_user)
    res = api_client.patch(f'/api/accounts/users/{student_user.id}/', {'email': 'admin@college.edu'}, format='json')
    assert res.status_code == 400
    assert 'email' in res.data


@pytest.mark.django_db
def test_admin_cannot_demote_or_delete_self(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    assert api_client.patch(f'/api/accounts/users/{admin_user.id}/', {'role': 'MENTOR'}, format='json').status_code == 400
    assert api_client.delete(f'/api/accounts/users/{admin_user.id}/').status_code == 400
    assert User.objects.filter(pk=admin_user.pk).exists()


@pytest.mark.django_db
def test_admin_deletes_user_without_records(api_client, admin_user, student_user):
    api_client.force_authenticate(user=admin_user)
    res = api_client.delete(f'/api/accounts/users/{student_user.id}/')
    assert res.status_code == 204
    assert not User.objects.filter(pk=student_user.pk).exists()


@pytest.mark.django_db
def test_admin_cannot_delete_user_with_academic_records(api_client, admin_user, student_user):
    from project_cycles.models import ProjectCycle
    from registrations.models import ProjectRegistration

    now = timezone.now()
    cycle = ProjectCycle.objects.create(
        name='C', academic_year='2026-2027', semester='Spring',
        registration_start=now - timedelta(days=1), registration_end=now + timedelta(days=5),
    )
    ProjectRegistration.objects.create(
        cycle=cycle, leader=student_user, title='T', domain='AI', problem_statement='p',
        abstract='a', proposed_solution='s', tech_stack='Django',
    )
    api_client.force_authenticate(user=admin_user)
    res = api_client.delete(f'/api/accounts/users/{student_user.id}/')
    assert res.status_code == 409
    assert res.data['can_deactivate'] is True
    assert User.objects.filter(pk=student_user.pk).exists()


@pytest.mark.django_db
def test_admin_sends_password_reset_link(api_client, admin_user, student_user):
    api_client.force_authenticate(user=admin_user)
    res = api_client.post(f'/api/accounts/users/{student_user.id}/send-password-reset/')
    assert res.status_code == 200
    assert len(mail.outbox) == 1
    assert '/reset-password?' in mail.outbox[0].body


@pytest.mark.django_db
def test_admin_sets_new_password_and_emails_it(api_client, admin_user, student_user):
    api_client.force_authenticate(user=admin_user)
    res = api_client.post(f'/api/accounts/users/{student_user.id}/set-password/', {
        'password': 'FreshPass#2026', 'send_email': True,
    }, format='json')
    assert res.status_code == 200, res.data
    assert res.data['email_sent'] is True
    student_user.refresh_from_db()
    assert student_user.check_password('FreshPass#2026')
    assert 'FreshPass#2026' in mail.outbox[0].body

    # Without email, generated password is returned to the admin
    res = api_client.post(f'/api/accounts/users/{student_user.id}/set-password/', {
        'password': '', 'send_email': False,
    }, format='json')
    assert res.status_code == 200
    student_user.refresh_from_db()
    assert student_user.check_password(res.data['generated_password'])


@pytest.mark.django_db
def test_non_admin_cannot_manage_users(api_client, admin_user, student_user):
    api_client.force_authenticate(user=student_user)
    assert api_client.patch(f'/api/accounts/users/{admin_user.id}/', {'first_name': 'X'}, format='json').status_code == 403
    assert api_client.delete(f'/api/accounts/users/{admin_user.id}/').status_code == 403
    assert api_client.post(f'/api/accounts/users/{admin_user.id}/set-password/', {}, format='json').status_code == 403
