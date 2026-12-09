import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserRole(models.TextChoices):
    ADMIN = 'ADMIN', 'Admin'
    COORDINATOR = 'COORDINATOR', 'Coordinator'
    MENTOR = 'MENTOR', 'Mentor'
    STUDENT = 'STUDENT', 'Student'


class UserManager(BaseUserManager):
    """Custom manager for email-authenticated User model."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError('Email address is required.')
        email = self.normalize_email(email).lower()
        enrollment_number = extra_fields.get('enrollment_number')
        if enrollment_number:
            extra_fields['enrollment_number'] = enrollment_number.strip().upper()
        else:
            extra_fields['enrollment_number'] = None

        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        extra_fields.setdefault('role', UserRole.STUDENT)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_verified', True)
        extra_fields.setdefault('role', UserRole.ADMIN)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User model using email as the unique login identifier."""

    username = None
    email = models.EmailField(unique=True, db_index=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.STUDENT,
        db_index=True,
    )
    enrollment_number = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
    )
    department = models.CharField(max_length=120, blank=True, default='')
    phone = models.CharField(max_length=20, blank=True, default='')
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    objects = UserManager()

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        if self.enrollment_number:
            self.enrollment_number = self.enrollment_number.strip().upper()
        else:
            self.enrollment_number = None
        super().save(*args, **kwargs)

    @property
    def full_name(self):
        name = f'{self.first_name} {self.last_name}'.strip()
        return name or self.email

    def __str__(self):
        return f'{self.full_name} ({self.role})'


class Invitation(models.Model):
    """Secure single-use expiring invitation for user onboarding."""

    email = models.EmailField(db_index=True)
    first_name = models.CharField(max_length=100, blank=True, default='')
    last_name = models.CharField(max_length=100, blank=True, default='')
    role = models.CharField(max_length=20, choices=UserRole.choices)
    enrollment_number = models.CharField(max_length=50, null=True, blank=True)
    department = models.CharField(max_length=120, blank=True, default='')
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sent_invitations',
    )
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    is_revoked = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode('utf-8')).hexdigest()

    @staticmethod
    def generate_raw_token() -> str:
        return secrets.token_urlsafe(32)

    @staticmethod
    def default_expiry():
        hours = getattr(settings, 'INVITATION_EXPIRY_HOURS', 72)
        return timezone.now() + timedelta(hours=hours)

    @property
    def status(self) -> str:
        if self.used_at is not None:
            return 'USED'
        if self.is_revoked:
            return 'REVOKED'
        if timezone.now() >= self.expires_at:
            return 'EXPIRED'
        return 'PENDING'

    def is_valid(self) -> bool:
        return self.status == 'PENDING'

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        if self.enrollment_number:
            self.enrollment_number = self.enrollment_number.strip().upper()
        else:
            self.enrollment_number = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f'Invitation({self.email}, {self.role}, {self.status})'
