from rest_framework import serializers

from teams.serializers import TeamSerializer

from .models import Project


class ProjectSerializer(serializers.ModelSerializer):
    cycle_name = serializers.CharField(source='cycle.name', read_only=True)
    team = TeamSerializer(read_only=True)

    class Meta:
        model = Project
        fields = [
            'id',
            'registration',
            'cycle',
            'cycle_name',
            'title',
            'domain',
            'problem_statement',
            'abstract',
            'proposed_solution',
            'tech_stack',
            'status',
            'team',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'registration', 'cycle', 'created_at', 'updated_at']
