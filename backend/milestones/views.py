from datetime import timedelta

from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import UserRole
from config.permissions import IsCoordinator
from mentor_assignments.models import MentorAssignment
from notifications.models import NotificationCategory
from notifications.services import notify_users
from teams.models import TeamMember

from .models import Milestone
from .serializers import MilestoneSerializer


class MilestoneViewSet(viewsets.ModelViewSet):
    """Milestones & deadlines managed by Coordinators and viewed by Mentors/Students."""

    serializer_class = MilestoneSerializer
    filterset_fields = ['cycle', 'team', 'is_mandatory']
    search_fields = ['title', 'description', 'cycle__name']
    ordering_fields = ['order', 'due_date', 'created_at']

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy'):
            return [IsCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        base = Milestone.objects.select_related('cycle', 'team', 'created_by')
        if user.role in (UserRole.COORDINATOR, UserRole.ADMIN):
            return base
        if user.role == UserRole.MENTOR:
            assigned_teams = MentorAssignment.objects.filter(mentor=user, is_active=True).values_list(
                'team_id', 'team__cycle_id'
            )
            team_ids = [t[0] for t in assigned_teams]
            cycle_ids = list({t[1] for t in assigned_teams})
            return base.filter(
                Q(team_id__in=team_ids) | Q(team__isnull=True, cycle_id__in=cycle_ids)
            ).distinct()
        if user.role == UserRole.STUDENT:
            memberships = TeamMember.objects.filter(
                student=user, is_active=True, team__is_active=True
            ).values_list('team_id', 'team__cycle_id')
            team_ids = [m[0] for m in memberships]
            cycle_ids = list({m[1] for m in memberships})
            return base.filter(
                Q(team_id__in=team_ids) | Q(team__isnull=True, cycle_id__in=cycle_ids)
            ).distinct()
        return base.none()

    def perform_create(self, serializer):
        milestone = serializer.save(created_by=self.request.user)
        # Notify relevant students and mentors
        if milestone.team_id:
            students = [
                m.student for m in TeamMember.objects.filter(team=milestone.team, is_active=True).select_related('student')
            ]
            mentors = [
                ma.mentor for ma in MentorAssignment.objects.filter(team=milestone.team, is_active=True).select_related('mentor')
            ]
        else:
            students = [
                m.student
                for m in TeamMember.objects.filter(
                    team__cycle=milestone.cycle, team__is_active=True, is_active=True
                ).select_related('student')
            ]
            mentors = [
                ma.mentor
                for ma in MentorAssignment.objects.filter(
                    team__cycle=milestone.cycle, is_active=True
                ).select_related('mentor')
            ]
        due_str = milestone.due_date.strftime('%Y-%m-%d %H:%M UTC')
        notify_users(
            recipients=students + mentors,
            category=NotificationCategory.DEADLINE,
            title=f'New Milestone: {milestone.title}',
            message=f'Milestone "{milestone.title}" is due on {due_str} ({milestone.cycle.name}).',
            link='/student/milestones',
        )

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        now = timezone.now()
        window_end = now + timedelta(days=30)
        qs = self.get_queryset().filter(due_date__gte=now, due_date__lte=window_end).order_by('due_date')[:15]
        return Response(self.get_serializer(qs, many=True).data)
