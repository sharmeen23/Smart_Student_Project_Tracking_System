from django.utils import timezone
from rest_framework import serializers

from .models import Milestone


class MilestoneSerializer(serializers.ModelSerializer):
    cycle_name = serializers.CharField(source='cycle.name', read_only=True)
    team_name = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Milestone
        fields = [
            'id',
            'cycle',
            'cycle_name',
            'team',
            'team_name',
            'title',
            'description',
            'due_date',
            'weightage',
            'order',
            'is_mandatory',
            'is_overdue',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def get_team_name(self, obj):
        return obj.team.name if obj.team else None

    def get_is_overdue(self, obj):
        return timezone.now() > obj.due_date

    def get_created_by_name(self, obj):
        return obj.created_by.full_name if obj.created_by else None

    def validate(self, attrs):
        cycle = attrs.get('cycle', getattr(self.instance, 'cycle', None))
        team = attrs.get('team', getattr(self.instance, 'team', None))
        if team and cycle and team.cycle_id != cycle.id:
            raise serializers.ValidationError({'team': 'Selected team does not belong to the selected project cycle.'})
        return attrs
