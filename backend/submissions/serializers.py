from rest_framework import serializers

from accounts.serializers import UserSummarySerializer

from .models import Submission, SubmissionFile


class SubmissionFileSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = SubmissionFile
        fields = [
            'id',
            'original_filename',
            'file_size',
            'content_type',
            'uploaded_at',
            'download_url',
        ]

    def get_download_url(self, obj):
        return f'/api/submissions/files/{obj.id}/download/'


class SubmissionSerializer(serializers.ModelSerializer):
    team_name = serializers.CharField(source='team.name', read_only=True)
    project_title = serializers.CharField(source='team.project.title', read_only=True)
    milestone_title = serializers.CharField(source='milestone.title', read_only=True)
    milestone_due_date = serializers.DateTimeField(source='milestone.due_date', read_only=True)
    submitted_by_detail = UserSummarySerializer(source='submitted_by', read_only=True)
    reviewed_by_name = serializers.SerializerMethodField()
    files = SubmissionFileSerializer(many=True, read_only=True)

    class Meta:
        model = Submission
        fields = [
            'id',
            'team',
            'team_name',
            'project_title',
            'milestone',
            'milestone_title',
            'milestone_due_date',
            'submitted_by',
            'submitted_by_detail',
            'version',
            'title',
            'notes',
            'status',
            'mentor_feedback',
            'reviewed_by',
            'reviewed_by_name',
            'reviewed_at',
            'submitted_at',
            'files',
        ]

    def get_reviewed_by_name(self, obj):
        return obj.reviewed_by.full_name if obj.reviewed_by else None


class SubmissionCreateSerializer(serializers.Serializer):
    team = serializers.IntegerField()
    milestone = serializers.IntegerField()
    title = serializers.CharField(max_length=255)
    notes = serializers.CharField(required=False, allow_blank=True, default='')


class SubmissionReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=['UNDER_REVIEW', 'REVISION_NEEDED', 'APPROVED'])
    mentor_feedback = serializers.CharField(required=False, allow_blank=True, default='')
