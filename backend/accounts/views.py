from django.db.models import Count, ProtectedError, Q
from django.utils import timezone
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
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
    AdminSetPasswordSerializer,
    AdminUserUpdateSerializer,
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    ForgotPasswordSerializer,
    generate_temporary_password,
    InvitationCreateSerializer,
    InvitationSerializer,
    ProfileUpdateSerializer,
    ResetPasswordSerializer,
    UserSerializer,
    UserSummarySerializer,
)
from .emails import send_account_credentials_email, send_invitation_email, send_password_reset_email
from .services import (
    accept_invitation,
    build_password_reset_url,
    confirm_password_reset,
    create_invitation,
    get_user_from_reset_link,
    get_valid_invitation_by_token,
    request_password_reset,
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


class ForgotPasswordView(APIView):
    """Email a password reset link. Always returns the same response to avoid revealing which emails exist."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_password_reset(serializer.validated_data['email'])
        return Response({
            'detail': 'If an active account exists for this email, a password reset link has been sent.',
        })


class ValidateResetLinkView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        user = get_user_from_reset_link(
            request.query_params.get('uid', ''),
            request.query_params.get('token', ''),
        )
        return Response({'valid': True, 'email': user.email})


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        confirm_password_reset(
            uid=serializer.validated_data['uid'],
            token=serializer.validated_data['token'],
            new_password=serializer.validated_data['new_password'],
        )
        return Response({'detail': 'Your password has been reset. You can now sign in with the new password.'})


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

    def create(self, request, *args, **kwargs):
        serializer = AdminUserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        should_email = serializer.validated_data.get('send_email', True)
        user = serializer.save()
        email_sent = False
        if should_email:
            email_sent = send_account_credentials_email(user, user._raw_password)
        data = UserSerializer(user).data
        data['email_sent'] = email_sent
        if not email_sent:
            # Lets the admin hand the password over manually if the email could not be delivered.
            data['generated_password'] = user._raw_password
        return Response(data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.pk == request.user.pk:
            if request.data.get('is_active') is False:
                return Response(
                    {'detail': 'You cannot deactivate your own admin account.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if 'role' in request.data and request.data.get('role') != UserRole.ADMIN:
                return Response(
                    {'detail': 'You cannot remove the Admin role from your own account.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        partial = kwargs.pop('partial', False)
        serializer = AdminUserUpdateSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(instance).data)

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user.pk == request.user.pk:
            return Response(
                {'detail': 'You cannot delete your own admin account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            user.delete()
        except ProtectedError:
            return Response(
                {
                    'detail': (
                        f'{user.full_name} has academic records (registrations, teams, submissions, '
                        'evaluations or mentor assignments) and cannot be deleted. Deactivate the account instead.'
                    ),
                    'can_deactivate': True,
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'], url_path='send-password-reset')
    def send_password_reset(self, request, pk=None):
        """Email the user a link to choose a new password themselves."""
        user = self.get_object()
        if not user.is_active:
            return Response(
                {'detail': 'Activate the account before sending a password reset link.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        sent = send_password_reset_email(user, build_password_reset_url(user))
        if not sent:
            return Response(
                {'detail': 'The reset email could not be sent. Check the SMTP settings in backend/.env.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response({'detail': f'Password reset link emailed to {user.email}.'})

    @action(detail=True, methods=['post'], url_path='set-password')
    def set_password(self, request, pk=None):
        """Set a new password (or generate one) and optionally email the new credentials."""
        user = self.get_object()
        serializer = AdminSetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        password = (serializer.validated_data.get('password') or '').strip() or generate_temporary_password()
        try:
            validate_password(password, user=user)
        except DjangoValidationError as exc:
            return Response({'password': list(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(password)
        user.save(update_fields=['password', 'updated_at'])

        email_sent = False
        if serializer.validated_data.get('send_email', True):
            email_sent = send_account_credentials_email(user, password)
        data = {'detail': 'Password updated.', 'email_sent': email_sent}
        if not email_sent:
            data['generated_password'] = password
        return Response(data)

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
        data['email_sent'] = send_invitation_email(invitation, invite_url)
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def resend(self, request, pk=None):
        invitation = self.get_object()
        invitation, raw_token, invite_url = resend_invitation(invitation)
        data = InvitationSerializer(invitation).data
        data['invite_url'] = invite_url
        data['token'] = raw_token
        data['email_sent'] = send_invitation_email(invitation, invite_url)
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
