from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User, UserRole
from config.permissions import IsCoordinator, IsMentor
from milestones.models import Milestone
from project_cycles.models import ProjectCycle
from teams.models import Team

from .models import Evaluation, EvaluationCategory, EvaluationCriteria
from .serializers import (
    EvaluationCriteriaSerializer,
    EvaluationHistorySerializer,
    EvaluationSerializer,
    EvaluationSubmitSerializer,
)
from .services import seed_default_criteria, submit_evaluation


class EvaluationCriteriaViewSet(viewsets.ModelViewSet):
    """Coordinator manages evaluation criteria; Mentors & Students read active criteria."""

    serializer_class = EvaluationCriteriaSerializer
    filterset_fields = ['cycle', 'category', 'is_active']
    search_fields = ['name', 'description']

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy', 'seed_defaults'):
            return [IsCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        qs = EvaluationCriteria.objects.select_related('cycle', 'created_by')
        if self.request.user.role in (UserRole.MENTOR, UserRole.STUDENT):
            return qs.filter(is_active=True)
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=False, methods=['post'], url_path='seed-defaults')
    def seed_defaults(self, request):
        cycle_id = request.data.get('cycle')
        cycle = ProjectCycle.objects.filter(pk=cycle_id).first()
        if not cycle:
            return Response({'cycle': 'Project cycle not found.'}, status=status.HTTP_404_NOT_FOUND)
        created = seed_default_criteria(cycle=cycle, coordinator=request.user)
        all_criteria = EvaluationCriteria.objects.filter(cycle=cycle)
        return Response({
            'created_count': len(created),
            'criteria': EvaluationCriteriaSerializer(all_criteria, many=True).data,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class EvaluationViewSet(viewsets.ModelViewSet):
    """Team and Individual evaluation endpoints with strict role isolation."""

    serializer_class = EvaluationSerializer
    http_method_names = ['get', 'post', 'head', 'options']
    filterset_fields = ['team', 'evaluation_type', 'student', 'milestone', 'is_published', 'team__cycle']
    search_fields = ['team__name', 'team__project__title', 'student__first_name', 'student__last_name']

    def get_permissions(self):
        if self.action == 'create':
            return [IsMentor()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        base = Evaluation.objects.select_related(
            'team',
            'team__project',
            'milestone',
            'evaluator',
            'student',
        ).prefetch_related(
            'scores__criteria',
            'history__evaluator',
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
                is_published=True,
                team__members__student=user,
                team__members__is_active=True,
            ).filter(
                Q(evaluation_type=EvaluationCategory.TEAM)
                | Q(evaluation_type=EvaluationCategory.INDIVIDUAL, student=user)
            ).distinct()
        return base.none()

    def create(self, request, *args, **kwargs):
        serializer = EvaluationSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        team = Team.objects.select_related('cycle', 'project').filter(pk=data['team']).first()
        if not team:
            return Response({'team': 'Team not found.'}, status=status.HTTP_404_NOT_FOUND)

        milestone = None
        if data.get('milestone'):
            milestone = Milestone.objects.filter(pk=data['milestone']).first()
            if not milestone:
                return Response({'milestone': 'Milestone not found.'}, status=status.HTTP_404_NOT_FOUND)

        student = None
        if data.get('student'):
            student = User.objects.filter(pk=data['student']).first()
            if not student:
                return Response({'student': 'Student not found.'}, status=status.HTTP_404_NOT_FOUND)

        evaluation = submit_evaluation(
            team=team,
            mentor=request.user,
            evaluation_type=data['evaluation_type'],
            scores_data=data['scores'],
            student=student,
            milestone=milestone,
            comments=data.get('comments', ''),
            is_published=data.get('is_published', True),
        )
        fresh = self.get_queryset().get(pk=evaluation.pk)
        return Response(EvaluationSerializer(fresh).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        evaluation = self.get_object()
        entries = evaluation.history.select_related('evaluator').all()
        return Response(EvaluationHistorySerializer(entries, many=True).data)
