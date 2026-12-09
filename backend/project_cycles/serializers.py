from rest_framework import serializers

from .models import ProjectCycle


class ProjectCycleSerializer(serializers.ModelSerializer):
    is_registration_open = serializers.BooleanField(read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = ProjectCycle
        fields = [
            'id',
            'name',
            'academic_year',
            'semester',
            'description',
            'registration_start',
            'registration_end',
            'min_team_size',
            'max_team_size',
            'is_active',
            'is_registration_open',
            'created_by',
            'created_by_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        return obj.created_by.full_name if obj.created_by else None

    def validate(self, attrs):
        min_size = attrs.get('min_team_size', getattr(self.instance, 'min_team_size', 2))
        max_size = attrs.get('max_team_size', getattr(self.instance, 'max_team_size', 4))
        start = attrs.get('registration_start', getattr(self.instance, 'registration_start', None))
        end = attrs.get('registration_end', getattr(self.instance, 'registration_end', None))

        if min_size < 1:
            raise serializers.ValidationError({'min_team_size': 'Minimum team size must be at least 1.'})
        if max_size < min_size:
            raise serializers.ValidationError({'max_team_size': 'Maximum team size must be >= minimum team size.'})
        if start and end and end <= start:
            raise serializers.ValidationError({'registration_end': 'Registration end must be after registration start.'})
        return attrs
