from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User, UserRole
from config.permissions import IsCoordinator
from teams.models import Team

from .models import MentorAssignment
from .serializers import AssignMentorSerializer, MentorAssignmentSerializer
from .services import assign_mentor, unassign_mentor


class MentorAssignmentViewSet(viewsets.ModelViewSet):
    """Coordinator assigns mentors; Mentors and Students see their own active assignments."""

    serializer_class = MentorAssignmentSerializer
    http_method_names = ['get', 'post', 'head', 'options']
    filterset_fields = ['is_active', 'team', 'mentor', 'team__cycle']
    search_fields = ['team__name', 'team__project__title', 'mentor__first_name', 'mentor__last_name', 'mentor__email']

    def get_permissions(self):
        if self.action in ('create', 'unassign'):
            return [IsCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        base = MentorAssignment.objects.select_related(
            'team',
            'team__project',
            'team__cycle',
            'mentor',
            'assigned_by',
        )
        if user.role in (UserRole.COORDINATOR, UserRole.ADMIN):
            return base
        if user.role == UserRole.MENTOR:
            return base.filter(mentor=user, is_active=True)
        if user.role == UserRole.STUDENT:
            return base.filter(
                is_active=True,
                team__members__student=user,
                team__members__is_active=True,
            ).distinct()
        return base.none()

    def create(self, request, *args, **kwargs):
        serializer = AssignMentorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        team = Team.objects.select_related('project', 'cycle').filter(pk=serializer.validated_data['team']).first()
        if not team:
            return Response({'team': 'Team not found.'}, status=status.HTTP_404_NOT_FOUND)
        mentor = User.objects.filter(pk=serializer.validated_data['mentor']).first()
        if not mentor:
            return Response({'mentor': 'Mentor not found.'}, status=status.HTTP_404_NOT_FOUND)

        assignment = assign_mentor(
            team=team,
            mentor=mentor,
            coordinator=request.user,
            notes=serializer.validated_data.get('notes', ''),
        )
        return Response(MentorAssignmentSerializer(assignment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def unassign(self, request, pk=None):
        assignment = self.get_object()
        updated = unassign_mentor(assignment=assignment, coordinator=request.user)
        return Response(MentorAssignmentSerializer(updated).data)
