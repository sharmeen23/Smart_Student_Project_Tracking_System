from django.conf import settings
from django.db import models


class RegistrationStatus(models.TextChoices):
    DRAFT = 'DRAFT', 'Draft'
    PENDING = 'PENDING', 'Pending Review'
    REVISION_REQUESTED = 'REVISION_REQUESTED', 'Revision Requested'
    RESUBMITTED = 'RESUBMITTED', 'Resubmitted'
    APPROVED = 'APPROVED', 'Approved'
    REJECTED = 'REJECTED', 'Rejected'
    WITHDRAWN = 'WITHDRAWN', 'Withdrawn'


ACTIVE_REGISTRATION_STATUSES = (
    RegistrationStatus.DRAFT,
    RegistrationStatus.PENDING,
    RegistrationStatus.REVISION_REQUESTED,
    RegistrationStatus.RESUBMITTED,
    RegistrationStatus.APPROVED,
)

EDITABLE_REGISTRATION_STATUSES = (
    RegistrationStatus.DRAFT,
    RegistrationStatus.PENDING,
    RegistrationStatus.REVISION_REQUESTED,
    RegistrationStatus.RESUBMITTED,
)


class ProjectRegistration(models.Model):
    """Team-based project registration proposal submitted by a Team Leader."""

    cycle = models.ForeignKey(
        'project_cycles.ProjectCycle',
        on_delete=models.PROTECT,
        related_name='registrations',
    )
    leader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='led_registrations',
    )
    title = models.CharField(max_length=255)
    domain = models.CharField(max_length=120)
    problem_statement = models.TextField()
    abstract = models.TextField()
    proposed_solution = models.TextField()
    tech_stack = models.CharField(max_length=500)
    status = models.CharField(
        max_length=30,
        choices=RegistrationStatus.choices,
        default=RegistrationStatus.DRAFT,
        db_index=True,
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    withdrawal_reason = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-created_at']

    def __str__(self):
        return f'{self.title} ({self.status})'


class RegistrationMember(models.Model):
    """Student member attached to a project registration."""

    registration = models.ForeignKey(
        ProjectRegistration,
        on_delete=models.CASCADE,
        related_name='members',
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='registration_memberships',
    )
    is_leader = models.BooleanField(default=False)
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='added_registration_members',
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_leader', 'joined_at']
        constraints = [
            models.UniqueConstraint(
                fields=['registration', 'student'],
                name='uniq_registration_student',
            ),
        ]

    def __str__(self):
        return f'{self.student.full_name} in reg #{self.registration_id}'


class ReviewAction(models.TextChoices):
    SUBMITTED = 'SUBMITTED', 'Submitted'
    RESUBMITTED = 'RESUBMITTED', 'Resubmitted'
    APPROVED = 'APPROVED', 'Approved'
    REJECTED = 'REJECTED', 'Rejected'
    REVISION_REQUESTED = 'REVISION_REQUESTED', 'Revision Requested'
    MEMBERS_EDITED = 'MEMBERS_EDITED', 'Members Edited'
    WITHDRAWN = 'WITHDRAWN', 'Withdrawn'


class RegistrationReview(models.Model):
    """Audit trail of registration submissions, member changes, and coordinator reviews."""

    registration = models.ForeignKey(
        ProjectRegistration,
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='registration_reviews',
    )
    action = models.CharField(max_length=30, choices=ReviewAction.choices)
    comments = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class WithdrawalStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    APPROVED = 'APPROVED', 'Approved'
    REJECTED = 'REJECTED', 'Rejected'


class WithdrawalRequest(models.Model):
    """Formal withdrawal request for an approved project/team."""

    registration = models.ForeignKey(
        ProjectRegistration,
        on_delete=models.PROTECT,
        related_name='withdrawal_requests',
    )
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='withdrawal_requests',
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='withdrawal_requests',
    )
    reason = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=WithdrawalStatus.choices,
        default=WithdrawalStatus.PENDING,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_withdrawals',
    )
    review_note = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
