from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import UserRole
from config.permissions import IsCoordinator

from .models import ProjectCycle
from .serializers import ProjectCycleSerializer


class ProjectCycleViewSet(viewsets.ModelViewSet):
    """Project Cycle management for Coordinators; read access for authenticated users."""

    serializer_class = ProjectCycleSerializer
    filterset_fields = ['is_active', 'academic_year', 'semester']
    search_fields = ['name', 'academic_year', 'semester', 'description']
    ordering_fields = ['created_at', 'registration_start', 'registration_end', 'name']

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy', 'toggle_active'):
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
