from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User, UserRole
from project_cycles.models import ProjectCycle


@pytest.fixture
def coordinator(db):
    return User.objects.create_user(
        email='coord@college.edu',
        password='Password123!',
        first_name='Prof',
        last_name='Kulkarni',
        role=UserRole.COORDINATOR,
        is_verified=True,
    )


@pytest.fixture
def student(db):
    return User.objects.create_user(
        email='stud@college.edu',
        password='Password123!',
        first_name='Sonia',
        last_name='Patel',
        role=UserRole.STUDENT,
        enrollment_number='ENR001',
        is_verified=True,
    )


@pytest.mark.django_db
def test_coordinator_creates_cycle_and_validates_bounds(coordinator, student):
    client = APIClient()
    client.force_authenticate(user=student)

    # Student cannot create cycle
    now = timezone.now()
    res = client.post('/api/project-cycles/', {
        'name': 'Spring 2027',
        'academic_year': '2026-2027',
        'semester': 'Spring',
        'registration_start': (now - timedelta(days=1)).isoformat(),
        'registration_end': (now + timedelta(days=10)).isoformat(),
        'min_team_size': 2,
        'max_team_size': 4,
    }, format='json')
    assert res.status_code == 403

    # Coordinator can create valid cycle
    client.force_authenticate(user=coordinator)
    res = client.post('/api/project-cycles/', {
        'name': 'Spring 2027',
        'academic_year': '2026-2027',
        'semester': 'Spring',
        'registration_start': (now - timedelta(days=1)).isoformat(),
        'registration_end': (now + timedelta(days=10)).isoformat(),
        'min_team_size': 2,
        'max_team_size': 4,
    }, format='json')
    assert res.status_code == 201
    assert res.data['is_registration_open'] is True

    # Invalid team size (min > max) rejected
    bad_res = client.post('/api/project-cycles/', {
        'name': 'Bad Cycle',
        'academic_year': '2026-2027',
        'semester': 'Fall',
        'registration_start': (now - timedelta(days=1)).isoformat(),
        'registration_end': (now + timedelta(days=10)).isoformat(),
        'min_team_size': 5,
        'max_team_size': 3,
    }, format='json')
    assert bad_res.status_code == 400
    assert ProjectCycle.objects.count() == 1
