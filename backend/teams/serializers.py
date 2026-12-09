from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from mentor_assignments.models import MentorAssignment

from .models import Team, TeamMember, TeamMembershipLog


class TeamMemberSerializer(serializers.ModelSerializer):
    student = UserSummarySerializer(read_only=True)

    class Meta:
        model = TeamMember
        fields = [
            'id',
            'student',
            'is_leader',
            'is_active',
            'change_reason',
            'joined_at',
            'left_at',
        ]


class TeamMembershipLogSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    student_enrollment = serializers.CharField(source='student.enrollment_number', read_only=True)
    changed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = TeamMembershipLog
        fields = [
            'id',
            'student',
            'student_name',
            'student_enrollment',
            'action',
            'reason',
            'changed_by',
            'changed_by_name',
            'created_at',
        ]

    def get_changed_by_name(self, obj):
        return obj.changed_by.full_name if obj.changed_by else 'System'


class TeamSerializer(serializers.ModelSerializer):
    project_id = serializers.IntegerField(source='project.id', read_only=True)
    project_title = serializers.CharField(source='project.title', read_only=True)
    project_domain = serializers.CharField(source='project.domain', read_only=True)
    project_status = serializers.CharField(source='project.status', read_only=True)
    cycle_name = serializers.CharField(source='cycle.name', read_only=True)
    min_team_size = serializers.IntegerField(source='cycle.min_team_size', read_only=True)
    max_team_size = serializers.IntegerField(source='cycle.max_team_size', read_only=True)
    leader = UserSummarySerializer(read_only=True)
    active_members = serializers.SerializerMethodField()
    all_members = TeamMemberSerializer(source='members', many=True, read_only=True)
    active_mentor = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = [
            'id',
            'name',
            'project_id',
            'project_title',
            'project_domain',
            'project_status',
            'cycle',
            'cycle_name',
            'min_team_size',
            'max_team_size',
            'leader',
            'is_active',
            'active_members',
            'all_members',
            'active_mentor',
            'created_at',
        ]

    def get_active_members(self, obj):
        active = [m for m in obj.members.all() if m.is_active]
        return TeamMemberSerializer(active, many=True).data

    def get_active_mentor(self, obj):
        assignment = next((a for a in obj.mentor_assignments.all() if a.is_active), None)
        if assignment is None:
            assignment = MentorAssignment.objects.filter(team=obj, is_active=True).select_related('mentor').first()
        if not assignment:
            return None
        return {
            'assignment_id': assignment.id,
            'mentor': UserSummarySerializer(assignment.mentor).data,
            'assigned_at': assignment.assigned_at,
            'notes': assignment.notes,
        }


class ModifyOfficialMembersSerializer(serializers.Serializer):
    add_student_ids = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    remove_student_ids = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    new_leader_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    reason = serializers.CharField()
