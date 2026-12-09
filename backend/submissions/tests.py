from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User, UserRole
from mentor_assignments.services import assign_mentor
from milestones.models import Milestone
from project_cycles.models import ProjectCycle
from registrations.services import approve_registration, create_registration


@pytest.fixture
def sub_env(db, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    coord = User.objects.create_user(
        email='coord_s@college.edu', password='Password123!',
        first_name='Coord', last_name='Sub', role=UserRole.COORDINATOR, is_verified=True,
    )
    mentor = User.objects.create_user(
        email='mentor_s@college.edu', password='Password123!',
        first_name='Dr', last_name='Rao', role=UserRole.MENTOR, is_verified=True,
    )
    other_mentor = User.objects.create_user(
        email='other_m@college.edu', password='Password123!',
        first_name='Other', last_name='Mentor', role=UserRole.MENTOR, is_verified=True,
    )
    s1 = User.objects.create_user(
        email='subs1@college.edu', password='Password123!',
        first_name='Lead', last_name='Student', role=UserRole.STUDENT, enrollment_number='SE1', is_verified=True,
    )
    s2 = User.objects.create_user(
        email='subs2@college.edu', password='Password123!',
        first_name='Team', last_name='Mate', role=UserRole.STUDENT, enrollment_number='SE2', is_verified=True,
    )
    outsider = User.objects.create_user(
        email='outsider@college.edu', password='Password123!',
        first_name='Out', last_name='Sider', role=UserRole.STUDENT, enrollment_number='SE3', is_verified=True,
    )
    now = timezone.now()
    cycle = ProjectCycle.objects.create(
        name='Sub Cycle', academic_year='2026-2027', semester='Sem 8',
        registration_start=now - timedelta(days=1), registration_end=now + timedelta(days=5),
        min_team_size=2, max_team_size=4, created_by=coord,
    )
    reg = create_registration(
        leader=s1, cycle=cycle,
        validated_data={
            'title': 'Submission Test Project', 'domain': 'Cloud', 'problem_statement': 'P',
            'abstract': 'A', 'proposed_solution': 'S', 'tech_stack': 'Django',
        },
        member_ids=[s2.id], submit=True,
    )
    _, _, team = approve_registration(registration=reg, coordinator=coord)
    assign_mentor(team=team, mentor=mentor, coordinator=coord)
    milestone = Milestone.objects.create(
        cycle=cycle, title='SRS Report', description='Submit SRS PDF',
        due_date=now + timedelta(days=7), weightage=20, order=1, created_by=coord,
    )
    return {
        'coord': coord, 'mentor': mentor, 'other_mentor': other_mentor,
        's1': s1, 's2': s2, 'outsider': outsider,
        'team': team, 'milestone': milestone,
    }


@pytest.mark.django_db
def test_submission_validation_versioning_review_and_download_isolation(sub_env):
    d = sub_env
    lead_client = APIClient()
    lead_client.force_authenticate(user=d['s1'])

    # Invalid file extension rejected
    bad_file = SimpleUploadedFile('malware.exe', b'MZ...', content_type='application/octet-stream')
    bad_res = lead_client.post('/api/submissions/', {
        'team': d['team'].id,
        'milestone': d['milestone'].id,
        'title': 'Bad Upload',
        'files': [bad_file],
    }, format='multipart')
    assert bad_res.status_code == 400

    # Non-leader team member cannot upload submission
    mate_client = APIClient()
    mate_client.force_authenticate(user=d['s2'])
    pdf1 = SimpleUploadedFile('srs_v1.pdf', b'%PDF-1.4 content v1', content_type='application/pdf')
    mate_res = mate_client.post('/api/submissions/', {
        'team': d['team'].id,
        'milestone': d['milestone'].id,
        'title': 'SRS Draft 1',
        'files': [pdf1],
    }, format='multipart')
    assert mate_res.status_code == 403

    # Leader uploads v1
    v1_res = lead_client.post('/api/submissions/', {
        'team': d['team'].id,
        'milestone': d['milestone'].id,
        'title': 'SRS Draft 1',
        'notes': 'First version',
        'files': [SimpleUploadedFile('srs_v1.pdf', b'%PDF-1.4 content v1', content_type='application/pdf')],
    }, format='multipart')
    assert v1_res.status_code == 201
    assert v1_res.data['version'] == 1
    file_id = v1_res.data['files'][0]['id']

    # Leader uploads v2 -> auto increments version while preserving v1
    v2_res = lead_client.post('/api/submissions/', {
        'team': d['team'].id,
        'milestone': d['milestone'].id,
        'title': 'SRS Final',
        'notes': 'Updated diagrams',
        'files': [SimpleUploadedFile('srs_v2.pdf', b'%PDF-1.4 content v2', content_type='application/pdf')],
    }, format='multipart')
    assert v2_res.status_code == 201
    assert v2_res.data['version'] == 2
    sub_id = v2_res.data['id']

    # Outsider and unassigned mentor cannot download file
    out_client = APIClient()
    out_client.force_authenticate(user=d['outsider'])
    assert out_client.get(f'/api/submissions/files/{file_id}/download/').status_code == 403

    other_m_client = APIClient()
    other_m_client.force_authenticate(user=d['other_mentor'])
    assert other_m_client.get(f'/api/submissions/files/{file_id}/download/').status_code == 403

    # Assigned mentor can download file and review submission
    mentor_client = APIClient()
    mentor_client.force_authenticate(user=d['mentor'])
    dl_res = mentor_client.get(f'/api/submissions/files/{file_id}/download/')
    assert dl_res.status_code == 200

    rev_res = mentor_client.post(f'/api/submissions/{sub_id}/review/', {
        'status': 'APPROVED',
        'mentor_feedback': 'Clear architecture and complete SRS.',
    }, format='json')
    assert rev_res.status_code == 200
    assert rev_res.data['status'] == 'APPROVED'
