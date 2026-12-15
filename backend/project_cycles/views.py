from django.db.models import ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import UserRole
from config.permissions import IsCoordinator

from .models import ProjectCycle
from .serializers import ProjectCycleSerializer
from .services import delete_cycle_with_related, get_cycle_related_counts


class ProjectCycleViewSet(viewsets.ModelViewSet):
    """Project Cycle management for Coordinators; read access for authenticated users."""

    serializer_class = ProjectCycleSerializer
    filterset_fields = ['is_active', 'academic_year', 'semester']
    search_fields = ['name', 'academic_year', 'semester', 'description']
    ordering_fields = ['created_at', 'registration_start', 'registration_end', 'name']

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy', 'toggle_active', 'delete_summary'):
            return [IsCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        qs = ProjectCycle.objects.select_related('created_by').all()
        if self.request.user.role in (UserRole.STUDENT, UserRole.MENTOR):
            return qs.filter(is_active=True)
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        cycle = self.get_object()
        cycle.is_active = not cycle.is_active
        cycle.save(update_fields=['is_active', 'updated_at'])
        return Response(self.get_serializer(cycle).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='delete-summary')
    def delete_summary(self, request, pk=None):
        """Counts of records that will be removed together with this cycle."""
        cycle = self.get_object()
        counts = get_cycle_related_counts(cycle)
        return Response({'id': cycle.id, 'name': cycle.name, 'has_related_data': any(counts.values()), 'counts': counts})

    def destroy(self, request, *args, **kwargs):
        """Delete a cycle.

        An empty cycle is deleted directly. A cycle that already has registrations, teams,
        submissions etc. is deleted only when ?force=true is passed, which removes that data too.
        """
        cycle = self.get_object()
        counts = get_cycle_related_counts(cycle)
        force = str(request.query_params.get('force', '')).lower() in ('1', 'true', 'yes')
        if any(counts.values()) and not force:
            return Response(
                {
                    'detail': 'This cycle has related data. Confirm deletion with force=true to remove it together with all related records.',
                    'counts': counts,
                },
                status=status.HTTP_409_CONFLICT,
            )
        try:
            removed = delete_cycle_with_related(cycle)
        except ProtectedError:
            return Response(
                {'detail': 'This cycle is still referenced by other records and cannot be deleted. Deactivate it instead.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'detail': 'Project cycle deleted.', 'removed': removed}, status=status.HTTP_200_OK)
