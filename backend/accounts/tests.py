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
