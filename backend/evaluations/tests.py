from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User, UserRole
from evaluations.models import EvaluationCategory, EvaluationCriteria, EvaluationHistory
from project_cycles.models import ProjectCycle


@pytest.mark.django_db
def test_full_end_to_end_lifecycle_and_reports(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    anon = APIClient()

    # 1. Admin user creates invitations for Coordinator, Mentor, and 2 Students
    admin = User.objects.create_superuser(
        email='e2e_admin@college.edu', password='AdminPass123!',
        first_name='Admin', last_name='Root', role=UserRole.ADMIN,
    )
    admin_client = APIClient()
    admin_client.force_authenticate(user=admin)

    invitees = [
        ('e2e_coord@college.edu', 'Coord', 'One', 'COORDINATOR', None),
        ('e2e_mentor@college.edu', 'Mentor', 'One', 'MENTOR', None),
        ('e2e_s1@college.edu', 'Student', 'One', 'STUDENT', 'E2E001'),
        ('e2e_s2@college.edu', 'Student', 'Two', 'STUDENT', 'E2E002'),
    ]
    tokens = {}
    for email, fn, ln, role, enr in invitees:
        res = admin_client.post('/api/accounts/invitations/', {
            'email': email, 'first_name': fn, 'last_name': ln,
            'role': role, 'enrollment_number': enr, 'department': 'CSE',
        }, format='json')
        assert res.status_code == 201
        tokens[email] = res.data['token']

    # Accept invitations (users set their own passwords)
    for email, token in tokens.items():
        acc = anon.post('/api/auth/invitations/accept/', {
            'token': token, 'password': 'UserPass123!', 'confirm_password': 'UserPass123!',
        }, format='json')
        assert acc.status_code == 201

    # Login helper
    def auth_client(email):
        login = anon.post('/api/auth/login/', {'email': email, 'password': 'UserPass123!'}, format='json')
        assert login.status_code == 200
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        return c, login.data['user']['id']

    coord_c, _ = auth_client('e2e_coord@college.edu')
    mentor_c, mentor_id = auth_client('e2e_mentor@college.edu')
    s1_c, s1_id = auth_client('e2e_s1@college.edu')
    s2_c, s2_id = auth_client('e2e_s2@college.edu')

    # 2. Coordinator creates Project Cycle + Evaluation Criteria + Milestone
    now = timezone.now()
    cycle_res = coord_c.post('/api/project-cycles/', {
        'name': 'Final Year 2027',
        'academic_year': '2026-2027',
        'semester': 'Sem 8',
        'registration_start': (now - timedelta(days=1)).isoformat(),
        'registration_end': (now + timedelta(days=10)).isoformat(),
        'min_team_size': 2,
        'max_team_size': 4,
    }, format='json')
    assert cycle_res.status_code == 201
    cycle_id = cycle_res.data['id']

    seed_res = coord_c.post('/api/evaluations/criteria/seed-defaults/', {'cycle': cycle_id}, format='json')
    assert seed_res.status_code == 201
    criteria_list = seed_res.data['criteria']
    team_criteria = [c for c in criteria_list if c['category'] == EvaluationCategory.TEAM]
    indiv_criteria = [c for c in criteria_list if c['category'] == EvaluationCategory.INDIVIDUAL]

    # 3. Student 1 registers Team with Student 2 -> Coordinator approves -> assigns Mentor
    reg_res = s1_c.post('/api/registrations/', {
        'cycle': cycle_id,
        'title': 'AI Campus Assistant',
        'domain': 'AI & NLP',
        'problem_statement': 'Students need instant academic advising.',
        'abstract': 'RAG-based campus assistant.',
        'proposed_solution': 'Vector search + Fast REST API.',
        'tech_stack': 'Django, React, SQLite',
        'member_ids': [s2_id],
        'submit': True,
    }, format='json')
    assert reg_res.status_code == 201
    reg_id = reg_res.data['id']

    app_res = coord_c.post(f'/api/registrations/{reg_id}/approve/', {'comments': 'Approved'}, format='json')
    assert app_res.status_code == 200
    team_id = app_res.data['team_id']

    assign_res = coord_c.post('/api/mentor-assignments/', {
        'team': team_id, 'mentor': mentor_id, 'notes': 'Guide weekly',
    }, format='json')
    assert assign_res.status_code == 201

    ms_res = coord_c.post('/api/milestones/', {
        'cycle': cycle_id,
        'title': 'Final Deliverable',
        'description': 'Final report & code',
        'due_date': (now + timedelta(days=5)).isoformat(),
        'weightage': 100,
        'order': 1,
    }, format='json')
    assert ms_res.status_code == 201
    ms_id = ms_res.data['id']

    # 4. Student submits work -> Mentor reviews -> Mentor submits Team & Individual Evaluations
    sub_res = s1_c.post('/api/submissions/', {
        'team': team_id,
        'milestone': ms_id,
        'title': 'Final Submission',
        'files': [SimpleUploadedFile('final.pdf', b'%PDF-1.4 final', content_type='application/pdf')],
    }, format='multipart')
    assert sub_res.status_code == 201
    sub_id = sub_res.data['id']

    rev_res = mentor_c.post(f'/api/submissions/{sub_id}/review/', {
        'status': 'APPROVED', 'mentor_feedback': 'Excellent implementation.',
    }, format='json')
    assert rev_res.status_code == 200

    # Marks exceeding max_marks rejected
    bad_eval = mentor_c.post('/api/evaluations/', {
        'team': team_id,
        'evaluation_type': 'TEAM',
        'scores': [{'criteria': team_criteria[0]['id'], 'marks_awarded': '999.00'}],
    }, format='json')
    assert bad_eval.status_code == 400

    # Valid Team Evaluation (60 max)
    team_scores = [
        {'criteria': c['id'], 'marks_awarded': str(float(c['max_marks']) - 2)}
        for c in team_criteria
    ]
    t_eval_res = mentor_c.post('/api/evaluations/', {
        'team': team_id,
        'milestone': ms_id,
        'evaluation_type': 'TEAM',
        'comments': 'Strong team synergy.',
        'is_published': True,
        'scores': team_scores,
    }, format='json')
    assert t_eval_res.status_code == 201
    t_eval_id = t_eval_res.data['id']

    # Updating Team Evaluation increments version & keeps history
    t_eval_res2 = mentor_c.post('/api/evaluations/', {
        'team': team_id,
        'milestone': ms_id,
        'evaluation_type': 'TEAM',
        'comments': 'Revised after demo.',
        'is_published': True,
        'scores': [{'criteria': c['id'], 'marks_awarded': str(float(c['max_marks']) - 1)} for c in team_criteria],
    }, format='json')
    assert t_eval_res2.status_code == 201
    assert t_eval_res2.data['version'] == 2
    assert EvaluationHistory.objects.filter(evaluation_id=t_eval_id).count() == 2

    # Individual Evaluations for s1 & s2
    for sid, offset in [(s1_id, 1), (s2_id, 3)]:
        i_res = mentor_c.post('/api/evaluations/', {
            'team': team_id,
            'milestone': ms_id,
            'evaluation_type': 'INDIVIDUAL',
            'student': sid,
            'comments': 'Good individual viva.',
            'is_published': True,
            'scores': [
                {'criteria': c['id'], 'marks_awarded': str(float(c['max_marks']) - offset)}
                for c in indiv_criteria
            ],
        }, format='json')
        assert i_res.status_code == 201

    # 5. Student 1 sees Team Evaluation + ONLY their own Individual Evaluation (not s2's!)
    s1_evals = s1_c.get('/api/evaluations/').data['results']
    assert len(s1_evals) == 2
    indiv_seen = [e for e in s1_evals if e['evaluation_type'] == 'INDIVIDUAL']
    assert len(indiv_seen) == 1
    assert indiv_seen[0]['student'] == s1_id

    # Notifications delivered to s1
    notif_res = s1_c.get('/api/notifications/unread-count/')
    assert notif_res.status_code == 200
    assert notif_res.data['unread_count'] >= 3

    # 6. Coordinator Reports & CSV export
    for ep in ['team-wise', 'student-wise', 'mentor-wise', 'cycle-wise', 'evaluations']:
        r_json = coord_c.get(f'/api/reports/{ep}/')
        assert r_json.status_code == 200
        assert len(r_json.data['results']) >= 1

        r_csv = coord_c.get(f'/api/reports/{ep}/?export=csv')
        assert r_csv.status_code == 200
        assert 'text/csv' in r_csv['Content-Type']

    # Student cannot access reports
    assert s1_c.get('/api/reports/team-wise/').status_code == 403
