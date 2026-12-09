from rest_framework import serializers

from accounts.serializers import UserSummarySerializer

from .models import MentorAssignment


class MentorAssignmentSerializer(serializers.ModelSerializer):
    mentor_detail = UserSummarySerializer(source='mentor', read_only=True)
    team_name = serializers.CharField(source='team.name', read_only=True)
    project_title = serializers.CharField(source='team.project.title', read_only=True)
    cycle_id = serializers.IntegerField(source='team.cycle_id', read_only=True)
    cycle_name = serializers.CharField(source='team.cycle.name', read_only=True)
    assigned_by_name = serializers.SerializerMethodField()

    class Meta:
        model = MentorAssignment
        fields = [
            'id',
            'team',
            'team_name',
            'project_title',
            'cycle_id',
            'cycle_name',
            'mentor',
            'mentor_detail',
            'assigned_by',
            'assigned_by_name',
            'is_active',
            'notes',
            'assigned_at',
            'unassigned_at',
        ]
        read_only_fields = ['id', 'assigned_by', 'is_active', 'assigned_at', 'unassigned_at']

    def get_assigned_by_name(self, obj):
        return obj.assigned_by.full_name if obj.assigned_by else None


class AssignMentorSerializer(serializers.Serializer):
    team = serializers.IntegerField()
    mentor = serializers.IntegerField()
    notes = serializers.CharField(required=False, allow_blank=True, default='')
