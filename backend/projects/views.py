from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import UserRole
from config.permissions import IsCoordinator

from .models import Project, ProjectStatus
from .serializers import ProjectSerializer


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    """Official approved projects with role-based and object-level isolation."""

    serializer_class = ProjectSerializer
    filterset_fields = ['cycle', 'status', 'domain']
    search_fields = ['title', 'domain', 'tech_stack', 'team__name']

    def get_permissions(self):
        if self.action == 'mark_completed':
            return [IsCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        base = Project.objects.select_related(
            'cycle',
            'registration',
            'team',
            'team__leader',
            'team__cycle',
        ).prefetch_related(
            'team__members__student',
            'team__mentor_assignments__mentor',
        )
        if user.role in (UserRole.COORDINATOR, UserRole.ADMIN):
            return base
        if user.role == UserRole.MENTOR:
            return base.filter(
                team__mentor_assignments__mentor=user,
                team__mentor_assignments__is_active=True,
            ).distinct()
        if user.role == UserRole.STUDENT:
            return base.filter(
                team__members__student=user,
                team__members__is_active=True,
            ).distinct()
        return base.none()

    @action(detail=True, methods=['post'], url_path='mark-completed')
    def mark_completed(self, request, pk=None):
        project = self.get_object()
        if project.status == ProjectStatus.WITHDRAWN:
            return Response(
                {'detail': 'Withdrawn projects cannot be marked completed.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        project.status = ProjectStatus.COMPLETED
        project.save(update_fields=['status', 'updated_at'])
        return Response(ProjectSerializer(project).data)
