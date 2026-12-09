from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import UserRole
from config.permissions import IsCoordinator, IsStudent
from project_cycles.models import ProjectCycle

from .models import ProjectRegistration, WithdrawalRequest
from .serializers import (
    ProjectRegistrationSerializer,
    RegistrationCreateSerializer,
    RegistrationMemberEditSerializer,
    RegistrationUpdateSerializer,
    ReviewDecisionSerializer,
    WithdrawalRequestSerializer,
    WithdrawalReviewSerializer,
    WithdrawSerializer,
)
from .services import (
    approve_registration,
    create_registration,
    create_withdrawal_request,
    edit_registration_members,
    reject_registration,
    request_revision,
    review_withdrawal_request,
    submit_registration,
    update_registration_proposal,
    withdraw_registration,
)


class ProjectRegistrationViewSet(viewsets.ModelViewSet):
    """Team registration lifecycle endpoints for Students and Coordinators."""

    serializer_class = ProjectRegistrationSerializer
    http_method_names = ['get', 'post', 'patch', 'head', 'options']
    filterset_fields = ['status', 'cycle']
    search_fields = ['title', 'domain', 'tech_stack', 'leader__first_name', 'leader__last_name', 'leader__enrollment_number']
    ordering_fields = ['created_at', 'updated_at', 'submitted_at']

    def get_permissions(self):
        if self.action == 'create':
            return [IsStudent()]
        if self.action in ('approve', 'reject', 'request_revision'):
            return [IsCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        base = ProjectRegistration.objects.select_related('cycle', 'leader', 'project', 'project__team').prefetch_related(
            'members__student',
            'reviews__reviewer',
        )
        if user.role in (UserRole.COORDINATOR, UserRole.ADMIN):
            return base
        if user.role == UserRole.STUDENT:
            return base.filter(Q(leader=user) | Q(members__student=user)).distinct()
        return base.none()

    def create(self, request, *args, **kwargs):
        serializer = RegistrationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        cycle = ProjectCycle.objects.filter(pk=data['cycle']).first()
        if not cycle:
            return Response({'cycle': 'Project cycle not found.'}, status=status.HTTP_404_NOT_FOUND)

        registration = create_registration(
            leader=request.user,
            cycle=cycle,
            validated_data=data,
            member_ids=data.get('member_ids', []),
            submit=data.get('submit', False),
        )
        return Response(ProjectRegistrationSerializer(registration).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        registration = self.get_object()
        if request.user.role not in (UserRole.STUDENT, UserRole.COORDINATOR):
            raise PermissionDenied('Not authorized to edit registrations.')
        serializer = RegistrationUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        updated = update_registration_proposal(
            registration=registration,
            actor=request.user,
            validated_data=data,
            member_ids=data.get('member_ids'),
        )
        return Response(ProjectRegistrationSerializer(self.get_queryset().get(pk=updated.pk)).data)

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        registration = self.get_object()
        updated = submit_registration(registration=registration, leader=request.user)
        return Response(ProjectRegistrationSerializer(self.get_queryset().get(pk=updated.pk)).data)

    @action(detail=True, methods=['post'], url_path='edit-members')
    def edit_members(self, request, pk=None):
        registration = self.get_object()
        serializer = RegistrationMemberEditSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = edit_registration_members(
            registration=registration,
            actor=request.user,
            **serializer.validated_data,
        )
        return Response(ProjectRegistrationSerializer(self.get_queryset().get(pk=updated.pk)).data)

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        registration = self.get_object()
        serializer = ReviewDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reg, project, team = approve_registration(
            registration=registration,
            coordinator=request.user,
            comments=serializer.validated_data.get('comments', ''),
        )
        data = ProjectRegistrationSerializer(self.get_queryset().get(pk=reg.pk)).data
        data['project_id'] = project.id
        data['team_id'] = team.id
        return Response(data)

    @action(detail=True, methods=['post'], url_path='request-revision')
    def request_revision(self, request, pk=None):
        registration = self.get_object()
        serializer = ReviewDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = request_revision(
            registration=registration,
            coordinator=request.user,
            comments=serializer.validated_data.get('comments', ''),
        )
        return Response(ProjectRegistrationSerializer(self.get_queryset().get(pk=updated.pk)).data)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        registration = self.get_object()
        serializer = ReviewDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = reject_registration(
            registration=registration,
            coordinator=request.user,
            comments=serializer.validated_data.get('comments', ''),
        )
        return Response(ProjectRegistrationSerializer(self.get_queryset().get(pk=updated.pk)).data)

    @action(detail=True, methods=['post'])
    def withdraw(self, request, pk=None):
        registration = self.get_object()
        serializer = WithdrawSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = withdraw_registration(
            registration=registration,
            actor=request.user,
            reason=serializer.validated_data['reason'],
        )
        return Response(ProjectRegistrationSerializer(self.get_queryset().get(pk=updated.pk)).data)

    @action(detail=True, methods=['post'], url_path='request-withdrawal')
    def request_withdrawal(self, request, pk=None):
        registration = self.get_object()
        serializer = WithdrawSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        wr = create_withdrawal_request(
            registration=registration,
            actor=request.user,
            reason=serializer.validated_data['reason'],
        )
        return Response(WithdrawalRequestSerializer(wr).data, status=status.HTTP_201_CREATED)


class WithdrawalRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """View and review formal withdrawal requests."""

    serializer_class = WithdrawalRequestSerializer
    filterset_fields = ['status']
    search_fields = ['registration__title', 'requested_by__first_name', 'requested_by__last_name', 'reason']

    def get_queryset(self):
        user = self.request.user
        base = WithdrawalRequest.objects.select_related(
            'registration',
            'registration__cycle',
            'project',
            'requested_by',
            'reviewed_by',
        )
        if user.role in (UserRole.COORDINATOR, UserRole.ADMIN):
            return base
        if user.role == UserRole.STUDENT:
            return base.filter(
                Q(requested_by=user) | Q(registration__members__student=user)
            ).distinct()
        return base.none()

    @action(detail=True, methods=['post'], permission_classes=[IsCoordinator])
    def review(self, request, pk=None):
        wr = self.get_object()
        serializer = WithdrawalReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = review_withdrawal_request(
            withdrawal_request=wr,
            coordinator=request.user,
            decision=serializer.validated_data['decision'],
            review_note=serializer.validated_data.get('review_note', ''),
        )
        return Response(WithdrawalRequestSerializer(updated).data)
