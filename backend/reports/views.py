import csv

from django.db.models import Count, Q
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User, UserRole
from config.permissions import IsAdminOrCoordinator, IsMentor, IsStudent
from evaluations.models import Evaluation, EvaluationCategory
from mentor_assignments.models import MentorAssignment
from milestones.models import Milestone
from project_cycles.models import ProjectCycle
from projects.models import Project, ProjectStatus
from registrations.models import (
    ProjectRegistration,
    RegistrationStatus,
    WithdrawalRequest,
    WithdrawalStatus,
)
from submissions.models import Submission, SubmissionStatus
from teams.models import Team, TeamMember


def _csv_response(filename: str, headers: list[str], rows: list[list]):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return response


class CoordinatorDashboardView(APIView):
    permission_classes = [IsAdminOrCoordinator]

    def get(self, request):
        now = timezone.now()
        cycles_total = ProjectCycle.objects.count()
        cycles_active = ProjectCycle.objects.filter(is_active=True).count()
        reg_counts = {
            row['status']: row['count']
            for row in ProjectRegistration.objects.values('status').annotate(count=Count('id'))
        }
        active_teams = Team.objects.filter(is_active=True).count()
        assigned_team_ids = set(
            MentorAssignment.objects.filter(is_active=True).values_list('team_id', flat=True)
        )
        unassigned_teams = Team.objects.filter(is_active=True).exclude(id__in=assigned_team_ids).count()

        projects_by_status = {
            row['status']: row['count']
            for row in Project.objects.values('status').annotate(count=Count('id'))
        }
        upcoming_milestones = list(
            Milestone.objects.filter(due_date__gte=now)
            .select_related('cycle')
            .order_by('due_date')[:5]
            .values('id', 'title', 'due_date', 'cycle__name')
        )
        recent_registrations = list(
            ProjectRegistration.objects.select_related('cycle', 'leader')
            .order_by('-updated_at')[:6]
            .values('id', 'title', 'status', 'cycle__name', 'leader__first_name', 'leader__last_name', 'updated_at')
        )
        projects_by_cycle = [
            {
                'cycle_id': c.id,
                'cycle_name': c.name,
                'registrations': c.registrations.count(),
                'teams': c.teams.filter(is_active=True).count(),
                'submissions': Submission.objects.filter(team__cycle=c).count(),
            }
            for c in ProjectCycle.objects.order_by('-created_at')[:6]
        ]

        return Response({
            'counts': {
                'cycles_total': cycles_total,
                'cycles_active': cycles_active,
                'registrations_total': sum(reg_counts.values()),
                'registrations_pending': reg_counts.get(RegistrationStatus.PENDING, 0) + reg_counts.get(RegistrationStatus.RESUBMITTED, 0),
                'registrations_approved': reg_counts.get(RegistrationStatus.APPROVED, 0),
                'active_teams': active_teams,
                'unassigned_teams': unassigned_teams,
                'active_mentors': User.objects.filter(role=UserRole.MENTOR, is_active=True).count(),
                'active_students': User.objects.filter(role=UserRole.STUDENT, is_active=True).count(),
                'projects_active': projects_by_status.get(ProjectStatus.ACTIVE, 0),
                'projects_completed': projects_by_status.get(ProjectStatus.COMPLETED, 0),
                'pending_withdrawals': WithdrawalRequest.objects.filter(status=WithdrawalStatus.PENDING).count(),
                'submissions_total': Submission.objects.count(),
                'submissions_pending_review': Submission.objects.filter(
                    status__in=[SubmissionStatus.SUBMITTED, SubmissionStatus.UNDER_REVIEW]
                ).count(),
                'evaluations_published': Evaluation.objects.filter(is_published=True).count(),
            },
            'registrations_by_status': [
                {'status': st, 'count': reg_counts.get(st, 0)}
                for st in RegistrationStatus.values
            ],
            'projects_by_cycle': projects_by_cycle,
            'upcoming_milestones': upcoming_milestones,
            'recent_registrations': recent_registrations,
        })


class MentorDashboardView(APIView):
    permission_classes = [IsMentor]

    def get(self, request):
        now = timezone.now()
        assignments = MentorAssignment.objects.filter(
            mentor=request.user, is_active=True
        ).select_related('team', 'team__project', 'team__cycle')
        team_ids = [a.team_id for a in assignments]
        cycle_ids = list({a.team.cycle_id for a in assignments})

        pending_subs = Submission.objects.filter(
            team_id__in=team_ids,
            status__in=[SubmissionStatus.SUBMITTED, SubmissionStatus.UNDER_REVIEW],
        ).count()
        total_subs = Submission.objects.filter(team_id__in=team_ids).count()
        evals_count = Evaluation.objects.filter(team_id__in=team_ids, evaluator=request.user).count()

        upcoming = list(
            Milestone.objects.filter(
                Q(team_id__in=team_ids) | Q(team__isnull=True, cycle_id__in=cycle_ids),
                due_date__gte=now,
            )
            .select_related('cycle')
            .order_by('due_date')[:6]
            .values('id', 'title', 'due_date', 'cycle__name')
        )
        recent_submissions = list(
            Submission.objects.filter(team_id__in=team_ids)
            .select_related('team', 'milestone')
            .order_by('-submitted_at')[:6]
            .values('id', 'title', 'version', 'status', 'submitted_at', 'team__name', 'milestone__title')
        )

        return Response({
            'counts': {
                'assigned_teams': len(team_ids),
                'pending_submissions': pending_subs,
                'total_submissions': total_subs,
                'evaluations_submitted': evals_count,
                'upcoming_deadlines': len(upcoming),
            },
            'upcoming_milestones': upcoming,
            'recent_submissions': recent_submissions,
        })


class StudentDashboardView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        now = timezone.now()
        user = request.user
        active_cycles = ProjectCycle.objects.filter(is_active=True).count()
        my_regs = ProjectRegistration.objects.filter(
            Q(leader=user) | Q(members__student=user)
        ).distinct().count()

        membership = TeamMember.objects.filter(
            student=user, is_active=True, team__is_active=True
        ).select_related('team', 'team__project', 'team__cycle', 'team__leader').first()

        team_data = None
        mentor_data = None
        upcoming = []
        submissions_count = 0
        team_marks = None
        individual_marks = None

        if membership:
            team = membership.team
            team_data = {
                'id': team.id,
                'name': team.name,
                'project_id': team.project_id,
                'project_title': team.project.title,
                'project_domain': team.project.domain,
                'cycle_id': team.cycle_id,
                'cycle_name': team.cycle.name,
                'is_leader': membership.is_leader,
                'member_count': team.members.filter(is_active=True).count(),
            }
            ma = MentorAssignment.objects.filter(team=team, is_active=True).select_related('mentor').first()
            if ma:
                mentor_data = {
                    'id': ma.mentor.id,
                    'full_name': ma.mentor.full_name,
                    'email': ma.mentor.email,
                    'department': ma.mentor.department,
                }
            upcoming = list(
                Milestone.objects.filter(
                    Q(team=team) | Q(team__isnull=True, cycle=team.cycle),
                    due_date__gte=now,
                )
                .order_by('due_date')[:5]
                .values('id', 'title', 'due_date')
            )
            submissions_count = Submission.objects.filter(team=team).count()
            team_eval = Evaluation.objects.filter(
                team=team, evaluation_type=EvaluationCategory.TEAM, is_published=True
            ).order_by('-updated_at').first()
            if team_eval:
                team_marks = {
                    'total_marks': float(team_eval.total_marks),
                    'max_total_marks': float(team_eval.max_total_marks),
                }
            indiv_eval = Evaluation.objects.filter(
                team=team, evaluation_type=EvaluationCategory.INDIVIDUAL, student=user, is_published=True
            ).order_by('-updated_at').first()
            if indiv_eval:
                individual_marks = {
                    'total_marks': float(indiv_eval.total_marks),
                    'max_total_marks': float(indiv_eval.max_total_marks),
                }

        return Response({
            'counts': {
                'active_cycles': active_cycles,
                'my_registrations': my_regs,
                'submissions_count': submissions_count,
                'upcoming_deadlines': len(upcoming),
            },
            'active_team': team_data,
            'assigned_mentor': mentor_data,
            'upcoming_milestones': upcoming,
            'marks': {
                'team': team_marks,
                'individual': individual_marks,
            },
        })


class TeamWiseReportView(APIView):
    permission_classes = [IsAdminOrCoordinator]

    def get(self, request):
        cycle_id = request.query_params.get('cycle')
        qs = Team.objects.select_related('project', 'cycle', 'leader').prefetch_related(
            'members', 'mentor_assignments__mentor', 'submissions', 'evaluations'
        )
        if cycle_id:
            qs = qs.filter(cycle_id=cycle_id)

        rows = []
        for team in qs:
            active_members = [m for m in team.members.all() if m.is_active]
            active_mentor = next((ma.mentor for ma in team.mentor_assignments.all() if ma.is_active), None)
            subs = list(team.submissions.all())
            approved_subs = sum(1 for s in subs if s.status == SubmissionStatus.APPROVED)
            team_eval = next(
                (e for e in team.evaluations.all() if e.evaluation_type == EvaluationCategory.TEAM and e.is_published),
                None,
            )
            rows.append({
                'team_id': team.id,
                'team_name': team.name,
                'cycle_name': team.cycle.name,
                'project_title': team.project.title,
                'domain': team.project.domain,
                'project_status': team.project.status,
                'leader_name': team.leader.full_name,
                'member_count': len(active_members),
                'mentor_name': active_mentor.full_name if active_mentor else 'Unassigned',
                'submissions_count': len(subs),
                'approved_submissions': approved_subs,
                'team_marks': float(team_eval.total_marks) if team_eval else None,
                'team_max_marks': float(team_eval.max_total_marks) if team_eval else None,
                'is_active': team.is_active,
            })

        if request.query_params.get('export') == 'csv':
            headers = [
                'Team ID', 'Team Name', 'Cycle', 'Project Title', 'Domain', 'Project Status',
                'Leader', 'Members', 'Mentor', 'Submissions', 'Approved Submissions',
                'Team Marks', 'Team Max Marks', 'Active',
            ]
            csv_rows = [
                [
                    r['team_id'], r['team_name'], r['cycle_name'], r['project_title'],
                    r['domain'], r['project_status'], r['leader_name'], r['member_count'],
                    r['mentor_name'], r['submissions_count'], r['approved_submissions'],
                    r['team_marks'] if r['team_marks'] is not None else '',
                    r['team_max_marks'] if r['team_max_marks'] is not None else '',
                    r['is_active'],
                ]
                for r in rows
            ]
            return _csv_response('team_wise_report.csv', headers, csv_rows)
        return Response({'results': rows})


class StudentWiseReportView(APIView):
    permission_classes = [IsAdminOrCoordinator]

    def get(self, request):
        cycle_id = request.query_params.get('cycle')
        qs = TeamMember.objects.filter(is_active=True).select_related(
            'student', 'team', 'team__project', 'team__cycle'
        )
        if cycle_id:
            qs = qs.filter(team__cycle_id=cycle_id)

        rows = []
        for tm in qs:
            team_eval = Evaluation.objects.filter(
                team=tm.team, evaluation_type=EvaluationCategory.TEAM, is_published=True
            ).order_by('-updated_at').first()
            indiv_eval = Evaluation.objects.filter(
                team=tm.team, evaluation_type=EvaluationCategory.INDIVIDUAL, student=tm.student, is_published=True
            ).order_by('-updated_at').first()

            t_marks = float(team_eval.total_marks) if team_eval else 0.0
            t_max = float(team_eval.max_total_marks) if team_eval else 0.0
            i_marks = float(indiv_eval.total_marks) if indiv_eval else 0.0
            i_max = float(indiv_eval.max_total_marks) if indiv_eval else 0.0

            rows.append({
                'student_id': tm.student_id,
                'enrollment_number': tm.student.enrollment_number,
                'student_name': tm.student.full_name,
                'email': tm.student.email,
                'department': tm.student.department,
                'team_name': tm.team.name,
                'project_title': tm.team.project.title,
                'cycle_name': tm.team.cycle.name,
                'is_leader': tm.is_leader,
                'team_marks': t_marks if team_eval else None,
                'team_max_marks': t_max if team_eval else None,
                'individual_marks': i_marks if indiv_eval else None,
                'individual_max_marks': i_max if indiv_eval else None,
                'combined_marks': (t_marks + i_marks) if (team_eval or indiv_eval) else None,
                'combined_max_marks': (t_max + i_max) if (team_eval or indiv_eval) else None,
            })

        if request.query_params.get('export') == 'csv':
            headers = [
                'Student ID', 'Enrollment No', 'Student Name', 'Email', 'Department',
                'Team', 'Project', 'Cycle', 'Is Leader',
                'Team Marks', 'Team Max', 'Individual Marks', 'Individual Max', 'Combined Marks', 'Combined Max',
            ]
            csv_rows = [
                [
                    r['student_id'], r['enrollment_number'], r['student_name'], r['email'],
                    r['department'], r['team_name'], r['project_title'], r['cycle_name'], r['is_leader'],
                    r['team_marks'] if r['team_marks'] is not None else '',
                    r['team_max_marks'] if r['team_max_marks'] is not None else '',
                    r['individual_marks'] if r['individual_marks'] is not None else '',
                    r['individual_max_marks'] if r['individual_max_marks'] is not None else '',
                    r['combined_marks'] if r['combined_marks'] is not None else '',
                    r['combined_max_marks'] if r['combined_max_marks'] is not None else '',
                ]
                for r in rows
            ]
            return _csv_response('student_wise_report.csv', headers, csv_rows)
        return Response({'results': rows})


class MentorWiseReportView(APIView):
    permission_classes = [IsAdminOrCoordinator]

    def get(self, request):
        cycle_id = request.query_params.get('cycle')
        mentors = User.objects.filter(role=UserRole.MENTOR).order_by('first_name', 'last_name')
        rows = []
        for mentor in mentors:
            assign_qs = MentorAssignment.objects.filter(mentor=mentor, is_active=True).select_related('team')
            if cycle_id:
                assign_qs = assign_qs.filter(team__cycle_id=cycle_id)
            assignments = list(assign_qs)
            team_ids = [a.team_id for a in assignments]
            team_names = [a.team.name for a in assignments]
            reviewed = Submission.objects.filter(
                team_id__in=team_ids, reviewed_by=mentor
            ).count()
            pending = Submission.objects.filter(
                team_id__in=team_ids,
                status__in=[SubmissionStatus.SUBMITTED, SubmissionStatus.UNDER_REVIEW],
            ).count()
            eval_count = Evaluation.objects.filter(team_id__in=team_ids, evaluator=mentor).count()
            rows.append({
                'mentor_id': mentor.id,
                'mentor_name': mentor.full_name,
                'email': mentor.email,
                'department': mentor.department,
                'assigned_teams_count': len(team_ids),
                'teams': ', '.join(team_names),
                'submissions_reviewed': reviewed,
                'pending_submissions': pending,
                'evaluations_submitted': eval_count,
            })

        if request.query_params.get('export') == 'csv':
            headers = [
                'Mentor ID', 'Mentor Name', 'Email', 'Department',
                'Assigned Teams Count', 'Teams', 'Submissions Reviewed',
                'Pending Submissions', 'Evaluations Submitted',
            ]
            csv_rows = [
                [
                    r['mentor_id'], r['mentor_name'], r['email'], r['department'],
                    r['assigned_teams_count'], r['teams'], r['submissions_reviewed'],
                    r['pending_submissions'], r['evaluations_submitted'],
                ]
                for r in rows
            ]
            return _csv_response('mentor_wise_report.csv', headers, csv_rows)
        return Response({'results': rows})


class CycleWiseReportView(APIView):
    permission_classes = [IsAdminOrCoordinator]

    def get(self, request):
        rows = []
        for cycle in ProjectCycle.objects.order_by('-created_at'):
            regs = cycle.registrations
            rows.append({
                'cycle_id': cycle.id,
                'cycle_name': cycle.name,
                'academic_year': cycle.academic_year,
                'semester': cycle.semester,
                'is_active': cycle.is_active,
                'total_registrations': regs.count(),
                'approved_registrations': regs.filter(status=RegistrationStatus.APPROVED).count(),
                'pending_registrations': regs.filter(
                    status__in=[RegistrationStatus.PENDING, RegistrationStatus.RESUBMITTED]
                ).count(),
                'rejected_registrations': regs.filter(status=RegistrationStatus.REJECTED).count(),
                'active_teams': cycle.teams.filter(is_active=True).count(),
                'milestones_count': cycle.milestones.count(),
                'submissions_count': Submission.objects.filter(team__cycle=cycle).count(),
            })

        if request.query_params.get('export') == 'csv':
            headers = [
                'Cycle ID', 'Cycle Name', 'Academic Year', 'Semester', 'Active',
                'Total Registrations', 'Approved', 'Pending/Resubmitted', 'Rejected',
                'Active Teams', 'Milestones', 'Submissions',
            ]
            csv_rows = [
                [
                    r['cycle_id'], r['cycle_name'], r['academic_year'], r['semester'], r['is_active'],
                    r['total_registrations'], r['approved_registrations'], r['pending_registrations'],
                    r['rejected_registrations'], r['active_teams'], r['milestones_count'], r['submissions_count'],
                ]
                for r in rows
            ]
            return _csv_response('cycle_wise_report.csv', headers, csv_rows)
        return Response({'results': rows})


class EvaluationReportView(APIView):
    permission_classes = [IsAdminOrCoordinator]

    def get(self, request):
        cycle_id = request.query_params.get('cycle')
        eval_type = request.query_params.get('evaluation_type')
        qs = Evaluation.objects.select_related(
            'team', 'team__project', 'team__cycle', 'evaluator', 'student'
        ).order_by('-updated_at')
        if cycle_id:
            qs = qs.filter(team__cycle_id=cycle_id)
        if eval_type:
            qs = qs.filter(evaluation_type=eval_type)

        rows = []
        for ev in qs:
            pct = round((float(ev.total_marks) / float(ev.max_total_marks)) * 100, 2) if ev.max_total_marks else 0.0
            rows.append({
                'evaluation_id': ev.id,
                'cycle_name': ev.team.cycle.name,
                'team_name': ev.team.name,
                'project_title': ev.team.project.title,
                'evaluation_type': ev.evaluation_type,
                'student_name': ev.student.full_name if ev.student else 'Team-wide',
                'enrollment_number': ev.student.enrollment_number if ev.student else '-',
                'evaluator_name': ev.evaluator.full_name,
                'total_marks': float(ev.total_marks),
                'max_total_marks': float(ev.max_total_marks),
                'percentage': pct,
                'is_published': ev.is_published,
                'version': ev.version,
                'updated_at': ev.updated_at.isoformat(),
            })

        if request.query_params.get('export') == 'csv':
            headers = [
                'Evaluation ID', 'Cycle', 'Team', 'Project', 'Type', 'Student',
                'Enrollment No', 'Evaluator', 'Total Marks', 'Max Marks', 'Percentage',
                'Published', 'Version', 'Updated At',
            ]
            csv_rows = [
                [
                    r['evaluation_id'], r['cycle_name'], r['team_name'], r['project_title'],
                    r['evaluation_type'], r['student_name'], r['enrollment_number'],
                    r['evaluator_name'], r['total_marks'], r['max_total_marks'],
                    r['percentage'], r['is_published'], r['version'], r['updated_at'],
                ]
                for r in rows
            ]
            return _csv_response('evaluations_report.csv', headers, csv_rows)
        return Response({'results': rows})
