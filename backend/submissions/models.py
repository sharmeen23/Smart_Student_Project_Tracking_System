import os
import uuid

from django.conf import settings
from django.db import models


def submission_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    unique_name = f'{uuid.uuid4().hex}{ext}'
    return f'submissions/team_{instance.submission.team_id}/milestone_{instance.submission.milestone_id}/{unique_name}'


class SubmissionStatus(models.TextChoices):
    SUBMITTED = 'SUBMITTED', 'Submitted'
    UNDER_REVIEW = 'UNDER_REVIEW', 'Under Review'
    REVISION_NEEDED = 'REVISION_NEEDED', 'Revision Needed'
    APPROVED = 'APPROVED', 'Approved'


class Submission(models.Model):
    """Versioned project submission uploaded by a Team Leader for a milestone."""

    team = models.ForeignKey(
        'teams.Team',
        on_delete=models.PROTECT,
        related_name='submissions',
    )
    milestone = models.ForeignKey(
        'milestones.Milestone',
        on_delete=models.PROTECT,
        related_name='submissions',
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='submitted_works',
    )
    version = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=255)
    notes = models.TextField(blank=True, default='')
    status = models.CharField(
        max_length=25,
        choices=SubmissionStatus.choices,
        default=SubmissionStatus.SUBMITTED,
        db_index=True,
    )
    mentor_feedback = models.TextField(blank=True, default='')
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_submissions',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-submitted_at', '-version']
        constraints = [
            models.UniqueConstraint(
                fields=['team', 'milestone', 'version'],
                name='uniq_team_milestone_version',
            ),
        ]

    def __str__(self):
        return f'{self.team.name} - {self.milestone.title} (v{self.version})'


class SubmissionFile(models.Model):
    """Attached file stored in Django media storage for a submission version."""

    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name='files',
    )
    file = models.FileField(upload_to=submission_upload_path)
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveBigIntegerField()
    content_type = models.CharField(max_length=120, blank=True, default='')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.original_filename} (v{self.submission.version})'
