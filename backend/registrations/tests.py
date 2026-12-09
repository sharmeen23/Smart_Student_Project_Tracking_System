from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User, UserRole
from project_cycles.models import ProjectCycle
from projects.models import Project
from registrations.models import ProjectRegistration, RegistrationStatus
from teams.models import Team, TeamMember


@pytest.fixture
def setup_actors(db):
    coord = User.objects.create_user(
        email='coord_r@college.edu', password='Password123!',
        first_name='Coord', last_name='One', role=UserRole.COORDINATOR, is_verified=True,
    )
    mentor = User.objects.create_user(
        email='mentor_r@college.edu', password='Password123!',
        first_name='Mentor', last_name='One', role=UserRole.MENTOR, is_verified=True,
    )
    s1 = User.objects.create_user(
        email='s1@college.edu', password='Password123!',
        first_name='Aarav', last_name='Verma', role=UserRole.STUDENT,
        enrollment_number='CS101', is_verified=True,
    )
    s2 = User.objects.create_user(
        email='s2@college.edu', password='Password123!',
        first_name='Diya', last_name='Nair', role=UserRole.STUDENT,
        enrollment_number='CS102', is_verified=True,
    )
    s3 = User.objects.create_user(
        email='s3@college.edu', password='Password123!',
        first_name='Kabir', last_name='Rao', role=UserRole.STUDENT,
        enrollment_number='CS103', is_verified=True,
    )
    s4 = User.objects.create_user(
        email='s4@college.edu', password='Password123!',
        first_name='Mira', last_name='Joshi', role=UserRole.STUDENT,
        enrollment_number='CS104', is_verified=True,
    )
    now = timezone.now()
    cycle = ProjectCycle.objects.create(
        name='Capstone 2027',
        academic_year='2026-2027',
        semester='Sem 8',
        registration_start=now - timedelta(days=1),
        registration_end=now + timedelta(days=14),
        min_team_size=2,
        max_team_size=3,
        created_by=coord,
    )
    return {'coord': coord, 'mentor': mentor, 's1': s1, 's2': s2, 's3': s3, 's4': s4, 'cycle': cycle}


def _proposal_payload(cycle_id, member_ids, submit=False, title='Smart Campus AI'):
    return {
        'cycle': cycle_id,
        'title': title,
        'domain': 'Artificial Intelligence',
        'problem_statement': 'Campus energy waste monitoring is manual.',
        'abstract': 'An IoT + ML energy optimization platform.',
        'proposed_solution': 'Deploy smart meters with anomaly detection.',
        'tech_stack': 'Python, Django, React, SQLite',
        'member_ids': member_ids,
        'submit': submit,
    }


@pytest.mark.django_db
def test_team_size_duplicate_membership_revision_and_atomic_approval(setup_actors):
    d = setup_actors
    c1 = APIClient()
    c1.force_authenticate(user=d['s1'])

    # Submitting with fewer than min_team_size fails
    too_small = c1.post('/api/registrations/', _proposal_payload(d['cycle'].id, [], submit=True), format='json')
    assert too_small.status_code == 400

    # Submitting with > max_team_size fails
    too_big = c1.post(
        '/api/registrations/',
        _proposal_payload(d['cycle'].id, [d['s2'].id, d['s3'].id, d['s4'].id], submit=True),
        format='json',
    )
    assert too_big.status_code == 400

    # Valid submission automatically includes leader (s1) + s2
    res = c1.post('/api/registrations/', _proposal_payload(d['cycle'].id, [d['s2'].id], submit=True), format='json')
    assert res.status_code == 201
    reg_id = res.data['id']
    assert res.data['status'] == RegistrationStatus.PENDING
    assert len(res.data['members']) == 2

    # Duplicate student membership blocked in same cycle
    c2 = APIClient()
    c2.force_authenticate(user=d['s3'])
    dup_res = c2.post(
        '/api/registrations/',
        _proposal_payload(d['cycle'].id, [d['s2'].id], submit=True, title='Other Team'),
        format='json',
    )
    assert dup_res.status_code == 400

    # Student s3 cannot view s1/s2's private registration
    assert c2.get(f'/api/registrations/{reg_id}/').status_code == 404

    # Coordinator requests revision
    coord_client = APIClient()
    coord_client.force_authenticate(user=d['coord'])
    rev_res = coord_client.post(
        f'/api/registrations/{reg_id}/request-revision/',
        {'comments': 'Clarify dataset size and evaluation metrics.'},
        format='json',
    )
    assert rev_res.status_code == 200
    assert rev_res.data['status'] == RegistrationStatus.REVISION_REQUESTED

    # Leader updates proposal & adds s3, then resubmits
    patch_res = c1.patch(
        f'/api/registrations/{reg_id}/',
        {'abstract': 'Updated abstract with 50k sensor samples.', 'member_ids': [d['s2'].id, d['s3'].id]},
        format='json',
    )
    assert patch_res.status_code == 200
    assert len(patch_res.data['members']) == 3

    resub_res = c1.post(f'/api/registrations/{reg_id}/submit/')
    assert resub_res.status_code == 200
    assert resub_res.data['status'] == RegistrationStatus.RESUBMITTED

    # Coordinator approves -> creates 1 Project, 1 Team, 3 TeamMembers atomically
    app_res = coord_client.post(f'/api/registrations/{reg_id}/approve/', {'comments': 'Great scope!'}, format='json')
    assert app_res.status_code == 200
    assert app_res.data['status'] == RegistrationStatus.APPROVED
    assert Project.objects.filter(registration_id=reg_id).count() == 1
    assert Team.objects.filter(project__registration_id=reg_id).count() == 1
    assert TeamMember.objects.filter(team__project__registration_id=reg_id, is_active=True).count() == 3

    # Post-approval member editing blocked on registration endpoint
    blocked_edit = c1.post(
        f'/api/registrations/{reg_id}/edit-members/',
        {'remove_student_ids': [d['s3'].id]},
        format='json',
    )
    assert blocked_edit.status_code == 400


@pytest.mark.django_db
def test_approval_transaction_rollback_on_failure(setup_actors):
    d = setup_actors
    c1 = APIClient()
    c1.force_authenticate(user=d['s1'])
    res = c1.post('/api/registrations/', _proposal_payload(d['cycle'].id, [d['s2'].id], submit=True), format='json')
    reg_id = res.data['id']

    coord_client = APIClient()
    coord_client.force_authenticate(user=d['coord'])

    with patch('registrations.services.TeamMember.objects.bulk_create', side_effect=RuntimeError('Simulated DB error')):
        with pytest.raises(RuntimeError):
            coord_client.post(f'/api/registrations/{reg_id}/approve/', {}, format='json')

    reg = ProjectRegistration.objects.get(pk=reg_id)
    assert reg.status == RegistrationStatus.PENDING
    assert Project.objects.filter(registration_id=reg_id).count() == 0
    assert Team.objects.count() == 0


@pytest.mark.django_db
def test_unapproved_withdrawal_and_approved_withdrawal_request(setup_actors):
    d = setup_actors
    c1 = APIClient()
    c1.force_authenticate(user=d['s1'])
    res = c1.post('/api/registrations/', _proposal_payload(d['cycle'].id, [d['s2'].id], submit=True), format='json')
    reg_id = res.data['id']

    # Direct withdrawal before approval succeeds
    w_res = c1.post(f'/api/registrations/{reg_id}/withdraw/', {'reason': 'Changing topic'}, format='json')
    assert w_res.status_code == 200
    assert w_res.data['status'] == RegistrationStatus.WITHDRAWN

    # Record preserved in DB; students can register a new team
    res2 = c1.post('/api/registrations/', _proposal_payload(d['cycle'].id, [d['s2'].id], submit=True, title='New Topic'), format='json')
    assert res2.status_code == 201
    reg2_id = res2.data['id']

    coord_client = APIClient()
    coord_client.force_authenticate(user=d['coord'])
    assert coord_client.post(f'/api/registrations/{reg2_id}/approve/', {}, format='json').status_code == 200

    # Student cannot directly withdraw approved project
    assert c1.post(f'/api/registrations/{reg2_id}/withdraw/', {'reason': 'Quit'}, format='json').status_code == 400

    # Student submits withdrawal request, Coordinator approves
    wr_res = c1.post(f'/api/registrations/{reg2_id}/request-withdrawal/', {'reason': 'Medical leave'}, format='json')
    assert wr_res.status_code == 201
    wr_id = wr_res.data['id']

    rev_wr = coord_client.post(
        f'/api/registrations/withdrawal-requests/{wr_id}/review/',
        {'decision': 'APPROVED', 'review_note': 'Approved due to valid medical grounds.'},
        format='json',
    )
    assert rev_wr.status_code == 200
    assert rev_wr.data['status'] == 'APPROVED'
    assert ProjectRegistration.objects.get(pk=reg2_id).status == RegistrationStatus.WITHDRAWN
    assert Project.objects.get(registration_id=reg2_id).status == 'WITHDRAWN'
    assert Team.objects.get(project__registration_id=reg2_id).is_active is False
