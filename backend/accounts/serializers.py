from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Invitation, User, UserRole


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'full_name',
            'role',
            'enrollment_number',
            'department',
            'phone',
            'is_active',
            'is_verified',
            'last_login',
            'created_at',
        ]
        read_only_fields = ['id', 'is_verified', 'last_login', 'created_at']


class UserSummarySerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'full_name',
            'role',
            'enrollment_number',
            'department',
        ]


class AdminUserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'role',
            'enrollment_number',
            'department',
            'phone',
            'password',
            'is_active',
        ]

    def validate(self, attrs):
        role = attrs.get('role', UserRole.STUDENT)
        enrollment = attrs.get('enrollment_number')
        if role == UserRole.STUDENT and not enrollment:
            raise serializers.ValidationError({'enrollment_number': 'Enrollment number is required for students.'})
        if enrollment:
            normalized = enrollment.strip().upper()
            if User.objects.filter(enrollment_number=normalized).exists():
                raise serializers.ValidationError({'enrollment_number': 'Enrollment number already exists.'})
            attrs['enrollment_number'] = normalized
        email = attrs['email'].strip().lower()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError({'email': 'Email already exists.'})
        attrs['email'] = email
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        validated_data.setdefault('is_verified', True)
        user = User.objects.create_user(password=password, **validated_data)
        return user


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'first_name',
            'last_name',
            'role',
            'enrollment_number',
            'department',
            'phone',
            'is_active',
        ]

    def validate_enrollment_number(self, value):
        if value:
            normalized = value.strip().upper()
            qs = User.objects.filter(enrollment_number=normalized)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError('Enrollment number already exists.')
            return normalized
        return None


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'department', 'phone']


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value

    def validate_new_password(self, value):
        try:
            validate_password(value, user=self.context['request'].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = User.USERNAME_FIELD

    def validate(self, attrs):
        if 'email' in attrs and attrs['email']:
            attrs['email'] = attrs['email'].strip().lower()
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


class InvitationSerializer(serializers.ModelSerializer):
    status = serializers.CharField(read_only=True)
    invited_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Invitation
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'role',
            'enrollment_number',
            'department',
            'status',
            'invited_by',
            'invited_by_name',
            'expires_at',
            'used_at',
            'is_revoked',
            'created_at',
            'updated_at',
        ]

    def get_invited_by_name(self, obj):
        return obj.invited_by.full_name if obj.invited_by else None


class InvitationCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    role = serializers.ChoiceField(choices=UserRole.choices)
    enrollment_number = serializers.CharField(max_length=50, required=False, allow_blank=True, allow_null=True, default=None)
    department = serializers.CharField(max_length=120, required=False, allow_blank=True, default='')


class AcceptInvitationSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    last_name = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default='')

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        return attrs
