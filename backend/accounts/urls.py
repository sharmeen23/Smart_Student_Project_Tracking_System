from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AcceptInvitationView,
    AdminInvitationViewSet,
    AdminStatsView,
    AdminUserViewSet,
    ChangePasswordView,
    ForgotPasswordView,
    LoginView,
    LogoutView,
    MentorDirectoryView,
    MeView,
    RefreshTokenView,
    ResetPasswordView,
    StudentSearchView,
    ValidateResetLinkView,
    VerifyInvitationView,
)

router = DefaultRouter()
router.register('users', AdminUserViewSet, basename='admin-users')
router.register('invitations', AdminInvitationViewSet, basename='admin-invitations')

auth_urlpatterns = [
    path('login/', LoginView.as_view(), name='auth-login'),
    path('refresh/', RefreshTokenView.as_view(), name='auth-refresh'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('me/', MeView.as_view(), name='auth-me'),
    path('change-password/', ChangePasswordView.as_view(), name='auth-change-password'),
    path('password-reset/', ForgotPasswordView.as_view(), name='auth-password-reset'),
    path('password-reset/validate/', ValidateResetLinkView.as_view(), name='auth-password-reset-validate'),
    path('password-reset/confirm/', ResetPasswordView.as_view(), name='auth-password-reset-confirm'),
    path('invitations/verify/', VerifyInvitationView.as_view(), name='invitation-verify'),
    path('invitations/accept/', AcceptInvitationView.as_view(), name='invitation-accept'),
]

accounts_urlpatterns = [
    path('', include(router.urls)),
    path('stats/', AdminStatsView.as_view(), name='admin-stats'),
    path('students/search/', StudentSearchView.as_view(), name='student-search'),
    path('mentors/', MentorDirectoryView.as_view(), name='mentor-directory'),
]
