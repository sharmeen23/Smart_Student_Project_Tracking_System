from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import UserRole
from config.permissions import IsCoordinator

from .models import Team
from .serializers import (
    ModifyOfficialMembersSerializer,
    TeamMembershipLogSerializer,
    TeamSerializer,
)
from .services import modify_official_team_members


class TeamViewSet(viewsets.ReadOnlyModelViewSet):
    """Official project teams with role-scoped access and Coordinator member edits."""

    serializer_class = TeamSerializer
    filterset_fields = ['cycle', 'is_active']
    search_fields = ['name', 'project__title', 'project__domain', 'leader__first_name', 'leader__last_name']

    def get_permissions(self):
        if self.action == 'modify_members':
            return [IsCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        base = Team.objects.select_related('project', 'cycle', 'leader').prefetch_related(
            'members__student',
            'mentor_assignments__mentor',
            'membership_logs__student',
            'membership_logs__changed_by',
        )
        if user.role in (UserRole.COORDINATOR, UserRole.ADMIN):
            return base
        if user.role == UserRole.MENTOR:
            return base.filter(
                mentor_assignments__mentor=user,
                mentor_assignments__is_active=True,
            ).distinct()
        if user.role == UserRole.STUDENT:
            return base.filter(
                members__student=user,
                members__is_active=True,
            ).distinct()
        return base.none()

    @action(detail=True, methods=['post'], url_path='modify-members')
    def modify_members(self, request, pk=None):
        team = self.get_object()
        serializer = ModifyOfficialMembersSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated_team = modify_official_team_members(
            team=team,
            coordinator=request.user,
            **serializer.validated_data,
        )
        fresh_team = self.get_queryset().get(pk=updated_team.pk)
        return Response(TeamSerializer(fresh_team).data)

    @action(detail=True, methods=['get'], url_path='membership-logs')
    def membership_logs(self, request, pk=None):
        team = self.get_object()
        logs = team.membership_logs.select_related('student', 'changed_by').all()
        return Response(TeamMembershipLogSerializer(logs, many=True).data)
