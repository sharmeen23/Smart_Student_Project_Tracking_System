from rest_framework import serializers

from accounts.serializers import UserSummarySerializer

from .models import (
    ProjectRegistration,
    RegistrationMember,
    RegistrationReview,
    WithdrawalRequest,
)


class RegistrationMemberSerializer(serializers.ModelSerializer):
    student = UserSummarySerializer(read_only=True)

    class Meta:
        model = RegistrationMember
        fields = ['id', 'student', 'is_leader', 'joined_at']


class RegistrationReviewSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.SerializerMethodField()

    class Meta:
        model = RegistrationReview
        fields = ['id', 'action', 'comments', 'reviewer', 'reviewer_name', 'created_at']

    def get_reviewer_name(self, obj):
        return obj.reviewer.full_name if obj.reviewer else 'System'


class ProjectRegistrationSerializer(serializers.ModelSerializer):
    cycle_name = serializers.CharField(source='cycle.name', read_only=True)
    cycle_min_team_size = serializers.IntegerField(source='cycle.min_team_size', read_only=True)
    cycle_max_team_size = serializers.IntegerField(source='cycle.max_team_size', read_only=True)
    leader = UserSummarySerializer(read_only=True)
    members = RegistrationMemberSerializer(many=True, read_only=True)
    reviews = RegistrationReviewSerializer(many=True, read_only=True)
    project_id = serializers.SerializerMethodField()
    team_id = serializers.SerializerMethodField()

    class Meta:
        model = ProjectRegistration
        fields = [
            'id',
            'cycle',
            'cycle_name',
            'cycle_min_team_size',
            'cycle_max_team_size',
            'leader',
            'title',
            'domain',
            'problem_statement',
            'abstract',
            'proposed_solution',
            'tech_stack',
            'status',
            'submitted_at',
            'approved_at',
            'withdrawn_at',
            'withdrawal_reason',
            'members',
            'reviews',
            'project_id',
            'team_id',
            'created_at',
            'updated_at',
        ]

    def get_project_id(self, obj):
        return obj.project.id if hasattr(obj, 'project') else None

    def get_team_id(self, obj):
        if hasattr(obj, 'project') and hasattr(obj.project, 'team'):
            return obj.project.team.id
        return None


class RegistrationCreateSerializer(serializers.Serializer):
    cycle = serializers.IntegerField()
    title = serializers.CharField(max_length=255)
    domain = serializers.CharField(max_length=120)
    problem_statement = serializers.CharField()
    abstract = serializers.CharField()
    proposed_solution = serializers.CharField()
    tech_stack = serializers.CharField(max_length=500)
    member_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list,
    )
    submit = serializers.BooleanField(required=False, default=False)


class RegistrationUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False)
    domain = serializers.CharField(max_length=120, required=False)
    problem_statement = serializers.CharField(required=False)
    abstract = serializers.CharField(required=False)
    proposed_solution = serializers.CharField(required=False)
    tech_stack = serializers.CharField(max_length=500, required=False)
    member_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
    )


class RegistrationMemberEditSerializer(serializers.Serializer):
    add_student_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list,
    )
    remove_student_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list,
    )
    new_leader_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    reason = serializers.CharField(required=False, allow_blank=True, default='')


class ReviewDecisionSerializer(serializers.Serializer):
    comments = serializers.CharField(required=False, allow_blank=True, default='')


class WithdrawSerializer(serializers.Serializer):
    reason = serializers.CharField()


class WithdrawalRequestSerializer(serializers.ModelSerializer):
    registration_title = serializers.CharField(source='registration.title', read_only=True)
    cycle_name = serializers.CharField(source='registration.cycle.name', read_only=True)
    requested_by_name = serializers.CharField(source='requested_by.full_name', read_only=True)
    reviewed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = WithdrawalRequest
        fields = [
            'id',
            'registration',
            'registration_title',
            'cycle_name',
            'project',
            'requested_by',
            'requested_by_name',
            'reason',
            'status',
            'reviewed_by',
            'reviewed_by_name',
            'review_note',
            'created_at',
            'reviewed_at',
        ]

    def get_reviewed_by_name(self, obj):
        return obj.reviewed_by.full_name if obj.reviewed_by else None


class WithdrawalReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=['APPROVED', 'REJECTED'])
    review_note = serializers.CharField(required=False, allow_blank=True, default='')
