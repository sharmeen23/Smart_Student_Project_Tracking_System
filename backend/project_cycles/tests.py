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


# ---------------------------------------------------------------------------
# Cycle deletion
# ---------------------------------------------------------------------------

def _make_cycle(coordinator, name='Delete Me'):
    now = timezone.now()
    return ProjectCycle.objects.create(
        name=name,
        academic_year='2026-2027',
        semester='Spring',
        registration_start=now - timedelta(days=1),
        registration_end=now + timedelta(days=10),
        created_by=coordinator,
    )


@pytest.mark.django_db
def test_coordinator_deletes_empty_cycle(coordinator, student):
    cycle = _make_cycle(coordinator)
    client = APIClient()

    client.force_authenticate(user=student)
    assert client.delete(f'/api/project-cycles/{cycle.id}/').status_code == 403

    client.force_authenticate(user=coordinator)
    res = client.delete(f'/api/project-cycles/{cycle.id}/')
    assert res.status_code == 200
    assert not ProjectCycle.objects.filter(pk=cycle.id).exists()


@pytest.mark.django_db
def test_deleting_cycle_with_data_requires_force_and_removes_everything(coordinator, student):
    from mentor_assignments.models import MentorAssignment
    from milestones.models import Milestone
    from projects.models import Project
    from registrations.models import ProjectRegistration, RegistrationMember
    from teams.models import Team, TeamMember

    mentor = User.objects.create_user(
        email='mentor@college.edu', password='Password123!', first_name='M', last_name='Entor',
        role=UserRole.MENTOR,
    )
    cycle = _make_cycle(coordinator)
    other = _make_cycle(coordinator, name='Keep Me')
    fields = dict(domain='AI', problem_statement='p', abstract='a', proposed_solution='s', tech_stack='Django')
    reg = ProjectRegistration.objects.create(cycle=cycle, leader=student, title='Tracker', status='APPROVED', **fields)
    RegistrationMember.objects.create(registration=reg, student=student)
    project = Project.objects.create(registration=reg, cycle=cycle, title='Tracker', **fields)
    team = Team.objects.create(project=project, cycle=cycle, name='Team A', leader=student)
    TeamMember.objects.create(team=team, student=student, is_leader=True)
    MentorAssignment.objects.create(team=team, mentor=mentor, assigned_by=coordinator)
    Milestone.objects.create(cycle=cycle, title='Synopsis', due_date=timezone.now() + timedelta(days=5))

    client = APIClient()
    client.force_authenticate(user=coordinator)

    summary = client.get(f'/api/project-cycles/{cycle.id}/delete-summary/')
    assert summary.status_code == 200
    assert summary.data['has_related_data'] is True
    assert summary.data['counts']['teams'] == 1

    blocked = client.delete(f'/api/project-cycles/{cycle.id}/')
    assert blocked.status_code == 409
    assert ProjectCycle.objects.filter(pk=cycle.id).exists()

    res = client.delete(f'/api/project-cycles/{cycle.id}/?force=true')
    assert res.status_code == 200, res.data
    assert not ProjectCycle.objects.filter(pk=cycle.id).exists()
    assert not Team.objects.exists()
    assert not Project.objects.exists()
    assert not ProjectRegistration.objects.exists()
    assert not Milestone.objects.exists()
    assert not MentorAssignment.objects.exists()
    # Users and other cycles are untouched
    assert User.objects.filter(pk=student.pk).exists()
    assert ProjectCycle.objects.filter(pk=other.pk).exists()
