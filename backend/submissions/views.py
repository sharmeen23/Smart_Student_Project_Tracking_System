from django.http import FileResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import UserRole
from config.permissions import IsMentor, IsStudent
from mentor_assignments.models import MentorAssignment
from milestones.models import Milestone
from teams.models import Team, TeamMember

from .models import Submission, SubmissionFile
from .serializers import (
    SubmissionCreateSerializer,
    SubmissionReviewSerializer,
    SubmissionSerializer,
)
from .services import create_submission, review_submission


class SubmissionViewSet(viewsets.ModelViewSet):
    """Versioned project submissions for Team Leaders and assigned Mentors."""

    serializer_class = SubmissionSerializer
    http_method_names = ['get', 'post', 'head', 'options']
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ['team', 'milestone', 'status', 'team__cycle']
    search_fields = ['title', 'notes', 'team__name', 'milestone__title']
    ordering_fields = ['submitted_at', 'version', 'status']

    def get_permissions(self):
        if self.action == 'create':
            return [IsStudent()]
        if self.action == 'review':
            return [IsMentor()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        base = Submission.objects.select_related(
            'team',
            'team__project',
            'milestone',
            'submitted_by',
            'reviewed_by',
        ).prefetch_related('files')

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

    def create(self, request, *args, **kwargs):
        serializer = SubmissionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        team = Team.objects.select_related('cycle', 'project').filter(pk=data['team']).first()
        if not team:
            return Response({'team': 'Team not found.'}, status=status.HTTP_404_NOT_FOUND)
        milestone = Milestone.objects.filter(pk=data['milestone']).first()
        if not milestone:
            return Response({'milestone': 'Milestone not found.'}, status=status.HTTP_404_NOT_FOUND)

        files = request.FILES.getlist('files') or request.FILES.getlist('file')
        submission = create_submission(
            team=team,
            milestone=milestone,
            user=request.user,
            title=data['title'],
            notes=data.get('notes', ''),
            files=files,
        )
        fresh = self.get_queryset().get(pk=submission.pk)
        return Response(SubmissionSerializer(fresh).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def review(self, request, pk=None):
        submission = self.get_object()
        serializer = SubmissionReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = review_submission(
            submission=submission,
            mentor=request.user,
            new_status=serializer.validated_data['status'],
            mentor_feedback=serializer.validated_data.get('mentor_feedback', ''),
        )
        fresh = self.get_queryset().get(pk=updated.pk)
        return Response(SubmissionSerializer(fresh).data)


class SubmissionFileDownloadView(APIView):
    """Protected file download endpoint enforcing team/mentor/coordinator access."""

    permission_classes = [IsAuthenticated]

    def get(self, request, file_id):
        sub_file = SubmissionFile.objects.select_related('submission__team').filter(pk=file_id).first()
        if not sub_file:
            return Response({'detail': 'File not found.'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        team = sub_file.submission.team
        allowed = False
        if user.role in (UserRole.COORDINATOR, UserRole.ADMIN):
            allowed = True
        elif user.role == UserRole.MENTOR:
            allowed = MentorAssignment.objects.filter(team=team, mentor=user, is_active=True).exists()
        elif user.role == UserRole.STUDENT:
            allowed = TeamMember.objects.filter(team=team, student=user, is_active=True).exists()

        if not allowed:
            raise PermissionDenied('You do not have permission to download this submission file.')

        return FileResponse(
            sub_file.file.open('rb'),
            as_attachment=True,
            filename=sub_file.original_filename,
        )
