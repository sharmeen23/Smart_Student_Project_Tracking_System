from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User, UserRole
from mentor_assignments.models import MentorAssignment
from project_cycles.models import ProjectCycle
from registrations.services import approve_registration, create_registration


@pytest.fixture
def team_env(db):
    coord = User.objects.create_user(
        email='coord_t@college.edu', password='Password123!',
        first_name='Coord', last_name='T', role=UserRole.COORDINATOR, is_verified=True,
    )
    m1 = User.objects.create_user(
        email='m1@college.edu', password='Password123!',
        first_name='Mentor', last_name='Alpha', role=UserRole.MENTOR, is_verified=True,
    )
    m2 = User.objects.create_user(
        email='m2@college.edu', password='Password123!',
        first_name='Mentor', last_name='Beta', role=UserRole.MENTOR, is_verified=True,
    )
    s1 = User.objects.create_user(
        email='ts1@college.edu', password='Password123!',
        first_name='T1', last_name='Leader', role=UserRole.STUDENT, enrollment_number='TE1', is_verified=True,
    )
    s2 = User.objects.create_user(
        email='ts2@college.edu', password='Password123!',
        first_name='T2', last_name='Member', role=UserRole.STUDENT, enrollment_number='TE2', is_verified=True,
    )
    s3 = User.objects.create_user(
        email='ts3@college.edu', password='Password123!',
        first_name='T3', last_name='New', role=UserRole.STUDENT, enrollment_number='TE3', is_verified=True,
    )
    now = timezone.now()
    cycle = ProjectCycle.objects.create(
        name='Cycle T', academic_year='2026-2027', semester='Sem 7',
        registration_start=now - timedelta(days=1), registration_end=now + timedelta(days=5),
        min_team_size=2, max_team_size=3, created_by=coord,
    )
    reg = create_registration(
        leader=s1, cycle=cycle,
        validated_data={
            'title': 'Team Project', 'domain': 'Web', 'problem_statement': 'P',
            'abstract': 'A', 'proposed_solution': 'S', 'tech_stack': 'Django',
        },
        member_ids=[s2.id], submit=True,
    )
    _, project, team = approve_registration(registration=reg, coordinator=coord)
    return {'coord': coord, 'm1': m1, 'm2': m2, 's1': s1, 's2': s2, 's3': s3, 'team': team, 'project': project}


@pytest.mark.django_db
def test_post_approval_team_member_edits_with_reason_and_leader_replacement(team_env):
    d = team_env
    coord_client = APIClient()
    coord_client.force_authenticate(user=d['coord'])

    # Student cannot modify official team members
    stud_client = APIClient()
    stud_client.force_authenticate(user=d['s1'])
    assert stud_client.post(
        f"/api/teams/{d['team'].id}/modify-members/",
        {'add_student_ids': [d['s3'].id], 'reason': 'Self edit'},
        format='json',
    ).status_code == 403

    # Removing leader without new_leader_id fails
    bad_remove = coord_client.post(
        f"/api/teams/{d['team'].id}/modify-members/",
        {'add_student_ids': [d['s3'].id], 'remove_student_ids': [d['s1'].id], 'reason': 'Leader transferred'},
        format='json',
    )
    assert bad_remove.status_code == 400

    # Valid post-approval edit: add s3, remove s1, appoint s2 as leader
    ok_res = coord_client.post(
        f"/api/teams/{d['team'].id}/modify-members/",
        {
            'add_student_ids': [d['s3'].id],
            'remove_student_ids': [d['s1'].id],
            'new_leader_id': d['s2'].id,
            'reason': 'Leader opted for internship; s2 appointed leader.',
        },
        format='json',
    )
    assert ok_res.status_code == 200
    assert ok_res.data['leader']['id'] == d['s2'].id
    assert len(ok_res.data['active_members']) == 2
    assert len(ok_res.data['all_members']) == 3  # Historical record preserved


@pytest.mark.django_db
def test_one_active_mentor_per_team_and_isolation(team_env):
    d = team_env
    coord_client = APIClient()
    coord_client.force_authenticate(user=d['coord'])

    res1 = coord_client.post('/api/mentor-assignments/', {
        'team': d['team'].id,
        'mentor': d['m1'].id,
        'notes': 'Primary AI mentor',
    }, format='json')
    assert res1.status_code == 201

    # Reassigning to m2 deactivates m1 and keeps strictly 1 active mentor
    res2 = coord_client.post('/api/mentor-assignments/', {
        'team': d['team'].id,
        'mentor': d['m2'].id,
        'notes': 'Reassigned mentor',
    }, format='json')
    assert res2.status_code == 201
    assert MentorAssignment.objects.filter(team=d['team'], is_active=True).count() == 1
    assert MentorAssignment.objects.filter(team=d['team']).count() == 2

    # Unassigned mentor m1 cannot access team
    m1_client = APIClient()
    m1_client.force_authenticate(user=d['m1'])
    assert m1_client.get(f"/api/teams/{d['team'].id}/").status_code == 404

    # Assigned mentor m2 can access team
    m2_client = APIClient()
    m2_client.force_authenticate(user=d['m2'])
    assert m2_client.get(f"/api/teams/{d['team'].id}/").status_code == 200
