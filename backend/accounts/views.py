from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from config.permissions import IsAdmin, IsAdminOrCoordinator

from .models import Invitation, User, UserRole
from .serializers import (
    AcceptInvitationSerializer,
    AdminUserCreateSerializer,
    AdminUserUpdateSerializer,
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    InvitationCreateSerializer,
    InvitationSerializer,
    ProfileUpdateSerializer,
    UserSerializer,
    UserSummarySerializer,
)
from .services import (
    accept_invitation,
    create_invitation,
    get_valid_invitation_by_token,
    resend_invitation,
)


class LoginView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = CustomTokenObtainPairSerializer


class RefreshTokenView(TokenRefreshView):
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                return Response(
                    {'detail': 'Invalid refresh token.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return Response({'detail': 'Logged out successfully.'}, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])
        return Response({'detail': 'Password updated successfully.'})


class VerifyInvitationView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        token = request.query_params.get('token', '')
        invitation = get_valid_invitation_by_token(token)
        return Response({
            'valid': True,
            'email': invitation.email,
            'first_name': invitation.first_name,
            'last_name': invitation.last_name,
            'role': invitation.role,
            'enrollment_number': invitation.enrollment_number,
            'department': invitation.department,
            'expires_at': invitation.expires_at,
        })


class AcceptInvitationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = AcceptInvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = accept_invitation(
            raw_token=serializer.validated_data['token'],
            password=serializer.validated_data['password'],
            first_name=serializer.validated_data.get('first_name', ''),
            last_name=serializer.validated_data.get('last_name', ''),
            phone=serializer.validated_data.get('phone', ''),
        )
        return Response(
            {
                'detail': 'Account created successfully. You may now sign in.',
                'user': UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminUserViewSet(viewsets.ModelViewSet):
    """Admin-only user management endpoints."""

    queryset = User.objects.all().order_by('-created_at')
    permission_classes = [IsAdmin]
    filterset_fields = ['role', 'is_active', 'department']
    search_fields = ['email', 'first_name', 'last_name', 'enrollment_number', 'department']
    ordering_fields = ['created_at', 'email', 'role', 'first_name']

    def get_serializer_class(self):
        if self.action == 'create':
            return AdminUserCreateSerializer
        if self.action in ('update', 'partial_update'):
            return AdminUserUpdateSerializer
        return UserSerializer

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.pk == request.user.pk and request.data.get('is_active') is False:
            return Response(
                {'detail': 'You cannot deactivate your own admin account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().update(request, *args, **kwargs)

    @action(detail=True, methods=['post'], url_path='toggle-active')
    def toggle_active(self, request, pk=None):
        user = self.get_object()
        if user.pk == request.user.pk:
            return Response(
                {'detail': 'You cannot deactivate your own admin account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.is_active = not user.is_active
        user.save(update_fields=['is_active', 'updated_at'])
        return Response(UserSerializer(user).data)


class AdminInvitationViewSet(viewsets.ModelViewSet):
    """Admin-only invitation management endpoints."""

    queryset = Invitation.objects.select_related('invited_by').all().order_by('-created_at')
    permission_classes = [IsAdmin]
    http_method_names = ['get', 'post', 'head', 'options']
    filterset_fields = ['role', 'is_revoked']
    search_fields = ['email', 'first_name', 'last_name', 'enrollment_number', 'department']

    def get_queryset(self):
        qs = super().get_queryset()
        status_filter = self.request.query_params.get('status')
        now = timezone.now()
        if status_filter == 'USED':
            qs = qs.filter(used_at__isnull=False)
        elif status_filter == 'REVOKED':
            qs = qs.filter(used_at__isnull=True, is_revoked=True)
        elif status_filter == 'EXPIRED':
            qs = qs.filter(used_at__isnull=True, is_revoked=False, expires_at__lte=now)
        elif status_filter == 'PENDING':
            qs = qs.filter(used_at__isnull=True, is_revoked=False, expires_at__gt=now)
        return qs

    def get_serializer_class(self):
        if self.action == 'create':
            return InvitationCreateSerializer
        return InvitationSerializer

    def create(self, request, *args, **kwargs):
        serializer = InvitationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invitation, raw_token, invite_url = create_invitation(
            invited_by=request.user,
            **serializer.validated_data,
        )
        data = InvitationSerializer(invitation).data
        data['invite_url'] = invite_url
        data['token'] = raw_token
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def resend(self, request, pk=None):
        invitation = self.get_object()
        invitation, raw_token, invite_url = resend_invitation(invitation)
        data = InvitationSerializer(invitation).data
        data['invite_url'] = invite_url
        data['token'] = raw_token
        return Response(data)

    @action(detail=True, methods=['post'])
    def revoke(self, request, pk=None):
        invitation = self.get_object()
        if invitation.used_at is not None:
            return Response(
                {'detail': 'Used invitations cannot be revoked.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        invitation.is_revoked = True
        invitation.save(update_fields=['is_revoked', 'updated_at'])
        return Response(InvitationSerializer(invitation).data)


class AdminStatsView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        now = timezone.now()
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        inactive_users = total_users - active_users
        role_counts = {
            row['role']: row['count']
            for row in User.objects.values('role').annotate(count=Count('id'))
        }
        inv_pending = Invitation.objects.filter(
            used_at__isnull=True, is_revoked=False, expires_at__gt=now
        ).count()
        inv_used = Invitation.objects.filter(used_at__isnull=False).count()
        inv_expired = Invitation.objects.filter(
            used_at__isnull=True, is_revoked=False, expires_at__lte=now
        ).count()
        inv_revoked = Invitation.objects.filter(
            used_at__isnull=True, is_revoked=True
        ).count()

        return Response({
            'users': {
                'total': total_users,
                'active': active_users,
                'inactive': inactive_users,
                'by_role': {
                    'ADMIN': role_counts.get(UserRole.ADMIN, 0),
                    'COORDINATOR': role_counts.get(UserRole.COORDINATOR, 0),
                    'MENTOR': role_counts.get(UserRole.MENTOR, 0),
                    'STUDENT': role_counts.get(UserRole.STUDENT, 0),
                },
            },
            'invitations': {
                'total': Invitation.objects.count(),
                'pending': inv_pending,
                'used': inv_used,
                'expired': inv_expired,
                'revoked': inv_revoked,
            },
        })


class StudentSearchView(generics.ListAPIView):
    """Search active students by enrollment number, name, or email."""

    permission_classes = [IsAuthenticated]
    serializer_class = UserSummarySerializer
    pagination_class = None

    def get_queryset(self):
        q = self.request.query_params.get('q', '').strip()
        qs = User.objects.filter(role=UserRole.STUDENT, is_active=True).order_by('enrollment_number', 'first_name')
        if q:
            qs = qs.filter(
                Q(enrollment_number__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(email__icontains=q)
            )
        return qs[:25]


class MentorDirectoryView(generics.ListAPIView):
    """List active mentors with their current active assigned team counts."""

    permission_classes = [IsAdminOrCoordinator]
    serializer_class = UserSummarySerializer
    pagination_class = None

    def get_queryset(self):
        q = self.request.query_params.get('q', '').strip()
        qs = User.objects.filter(role=UserRole.MENTOR, is_active=True).order_by('first_name', 'last_name')
        if q:
            qs = qs.filter(
                Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(email__icontains=q)
                | Q(department__icontains=q)
            )
        return qs
