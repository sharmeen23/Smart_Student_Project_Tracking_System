from rest_framework import serializers

from accounts.serializers import UserSummarySerializer

from .models import (
    Evaluation,
    EvaluationCategory,
    EvaluationCriteria,
    EvaluationHistory,
    EvaluationScore,
)


class EvaluationCriteriaSerializer(serializers.ModelSerializer):
    cycle_name = serializers.CharField(source='cycle.name', read_only=True)

    class Meta:
        model = EvaluationCriteria
        fields = [
            'id',
            'cycle',
            'cycle_name',
            'category',
            'name',
            'description',
            'max_marks',
            'display_order',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_max_marks(self, value):
        if value <= 0:
            raise serializers.ValidationError('Maximum marks must be greater than zero.')
        return value


class EvaluationScoreSerializer(serializers.ModelSerializer):
    criteria_name = serializers.CharField(source='criteria.name', read_only=True)
    max_marks = serializers.DecimalField(source='criteria.max_marks', max_digits=6, decimal_places=2, read_only=True)

    class Meta:
        model = EvaluationScore
        fields = ['id', 'criteria', 'criteria_name', 'max_marks', 'marks_awarded', 'remarks']


class EvaluationHistorySerializer(serializers.ModelSerializer):
    evaluator_name = serializers.SerializerMethodField()

    class Meta:
        model = EvaluationHistory
        fields = [
            'id',
            'version',
            'evaluator',
            'evaluator_name',
            'total_marks',
            'max_total_marks',
            'comments',
            'is_published',
            'scores_snapshot',
            'recorded_at',
        ]

    def get_evaluator_name(self, obj):
        return obj.evaluator.full_name if obj.evaluator else None


class EvaluationSerializer(serializers.ModelSerializer):
    team_name = serializers.CharField(source='team.name', read_only=True)
    project_title = serializers.CharField(source='team.project.title', read_only=True)
    cycle_id = serializers.IntegerField(source='team.cycle_id', read_only=True)
    milestone_title = serializers.SerializerMethodField()
    evaluator_name = serializers.CharField(source='evaluator.full_name', read_only=True)
    student_detail = UserSummarySerializer(source='student', read_only=True)
    scores = EvaluationScoreSerializer(many=True, read_only=True)
    history = EvaluationHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Evaluation
        fields = [
            'id',
            'team',
            'team_name',
            'project_title',
            'cycle_id',
            'milestone',
            'milestone_title',
            'evaluator',
            'evaluator_name',
            'evaluation_type',
            'student',
            'student_detail',
            'total_marks',
            'max_total_marks',
            'comments',
            'is_published',
            'version',
            'scores',
            'history',
            'created_at',
            'updated_at',
        ]

    def get_milestone_title(self, obj):
        return obj.milestone.title if obj.milestone else None


class ScoreInputSerializer(serializers.Serializer):
    criteria = serializers.IntegerField()
    marks_awarded = serializers.DecimalField(max_digits=6, decimal_places=2)
    remarks = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')


class EvaluationSubmitSerializer(serializers.Serializer):
    team = serializers.IntegerField()
    milestone = serializers.IntegerField(required=False, allow_null=True, default=None)
    evaluation_type = serializers.ChoiceField(choices=EvaluationCategory.choices)
    student = serializers.IntegerField(required=False, allow_null=True, default=None)
    comments = serializers.CharField(required=False, allow_blank=True, default='')
    is_published = serializers.BooleanField(required=False, default=True)
    scores = ScoreInputSerializer(many=True)
