from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import Invitation, User, UserRole


def build_invite_url(raw_token: str) -> str:
    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    return f'{frontend_url}/accept-invitation?token={raw_token}'


@transaction.atomic
def create_invitation(
    *,
    email: str,
    role: str,
    invited_by,
    first_name: str = '',
    last_name: str = '',
    enrollment_number: str | None = None,
    department: str = '',
):
    normalized_email = email.strip().lower()
    normalized_enrollment = enrollment_number.strip().upper() if enrollment_number else None

    if User.objects.filter(email=normalized_email).exists():
        raise ValidationError({'email': 'A user with this email already exists.'})

    if role == UserRole.STUDENT and not normalized_enrollment:
        raise ValidationError({'enrollment_number': 'Enrollment number is required for student invitations.'})

    if normalized_enrollment and User.objects.filter(enrollment_number=normalized_enrollment).exists():
        raise ValidationError({'enrollment_number': 'A student with this enrollment number already exists.'})

    # Revoke any previously active pending invitations for the same email
    Invitation.objects.filter(
        email=normalized_email,
        used_at__isnull=True,
        is_revoked=False,
    ).update(is_revoked=True, updated_at=timezone.now())

    raw_token = Invitation.generate_raw_token()
    invitation = Invitation.objects.create(
        email=normalized_email,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        role=role,
        enrollment_number=normalized_enrollment,
        department=department.strip(),
        token_hash=Invitation.hash_token(raw_token),
        invited_by=invited_by,
        expires_at=Invitation.default_expiry(),
    )
    return invitation, raw_token, build_invite_url(raw_token)


@transaction.atomic
def resend_invitation(invitation: Invitation):
    if invitation.used_at is not None:
        raise ValidationError({'detail': 'This invitation has already been used.'})
    if User.objects.filter(email=invitation.email).exists():
        raise ValidationError({'detail': 'A user with this email already exists.'})

    raw_token = Invitation.generate_raw_token()
    invitation.token_hash = Invitation.hash_token(raw_token)
    invitation.expires_at = Invitation.default_expiry()
    invitation.is_revoked = False
    invitation.save(update_fields=['token_hash', 'expires_at', 'is_revoked', 'updated_at'])
    return invitation, raw_token, build_invite_url(raw_token)


def get_valid_invitation_by_token(raw_token: str) -> Invitation:
    if not raw_token:
        raise ValidationError({'token': 'Invitation token is required.'})
    token_hash = Invitation.hash_token(raw_token.strip())
    invitation = Invitation.objects.filter(token_hash=token_hash).first()
    if not invitation:
        raise ValidationError({'token': 'Invalid invitation link.'})
    if invitation.used_at is not None:
        raise ValidationError({'token': 'This invitation link has already been used.'})
    if invitation.is_revoked:
        raise ValidationError({'token': 'This invitation has been revoked.'})
    if timezone.now() >= invitation.expires_at:
        raise ValidationError({'token': 'This invitation link has expired.'})
    return invitation


@transaction.atomic
def accept_invitation(
    *,
    raw_token: str,
    password: str,
    first_name: str = '',
    last_name: str = '',
    phone: str = '',
):
    invitation = get_valid_invitation_by_token(raw_token)

    if User.objects.filter(email=invitation.email).exists():
        raise ValidationError({'email': 'An account with this email already exists.'})

    if invitation.enrollment_number and User.objects.filter(
        enrollment_number=invitation.enrollment_number
    ).exists():
        raise ValidationError({'enrollment_number': 'This enrollment number is already registered.'})

    resolved_first = (first_name or invitation.first_name).strip()
    resolved_last = (last_name or invitation.last_name).strip()
    if not resolved_first or not resolved_last:
        raise ValidationError({'first_name': 'First name and last name are required.'})

    candidate_user = User(
        email=invitation.email,
        first_name=resolved_first,
        last_name=resolved_last,
        role=invitation.role,
        enrollment_number=invitation.enrollment_number,
        department=invitation.department,
        phone=phone.strip(),
        is_active=True,
        is_verified=True,
    )
    try:
        validate_password(password, user=candidate_user)
    except DjangoValidationError as exc:
        raise ValidationError({'password': list(exc.messages)})

    candidate_user.set_password(password)
    candidate_user.save()

    invitation.used_at = timezone.now()
    invitation.save(update_fields=['used_at', 'updated_at'])

    return candidate_user


# ---------------------------------------------------------------------------
# Password reset (forgot password)
# ---------------------------------------------------------------------------

def build_password_reset_url(user: User) -> str:
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    return f'{frontend_url}/reset-password?uid={uid}&token={token}'


def request_password_reset(email: str) -> None:
    """Send a reset link if an active account exists. Silent otherwise (no account enumeration)."""
    from .emails import send_password_reset_email

    user = User.objects.filter(email=email.strip().lower(), is_active=True).first()
    if user is None:
        return
    send_password_reset_email(user, build_password_reset_url(user))


def get_user_from_reset_link(uid: str, token: str) -> User:
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.encoding import force_str
    from django.utils.http import urlsafe_base64_decode

    invalid = ValidationError({'token': 'This password reset link is invalid or has expired. Please request a new one.'})
    try:
        user_pk = force_str(urlsafe_base64_decode(uid or ''))
        user = User.objects.get(pk=user_pk, is_active=True)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        raise invalid
    if not default_token_generator.check_token(user, token or ''):
        raise invalid
    return user


@transaction.atomic
def confirm_password_reset(*, uid: str, token: str, new_password: str) -> User:
    user = get_user_from_reset_link(uid, token)
    try:
        validate_password(new_password, user=user)
    except DjangoValidationError as exc:
        raise ValidationError({'new_password': list(exc.messages)})
    # Changing the password invalidates the token, so each link works only once.
    user.set_password(new_password)
    user.save(update_fields=['password', 'updated_at'])
    return user
