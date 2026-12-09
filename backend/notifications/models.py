from django.conf import settings
from django.db import models


class NotificationCategory(models.TextChoices):
    REGISTRATION = 'REGISTRATION', 'Registration'
    REVISION = 'REVISION', 'Revision'
    MEMBERSHIP = 'MEMBERSHIP', 'Membership'
    MENTOR = 'MENTOR', 'Mentor'
    DEADLINE = 'DEADLINE', 'Deadline'
    SUBMISSION = 'SUBMISSION', 'Submission'
    FEEDBACK = 'FEEDBACK', 'Feedback'
    EVALUATION = 'EVALUATION', 'Evaluation'
    WITHDRAWAL = 'WITHDRAWAL', 'Withdrawal'
    GENERAL = 'GENERAL', 'General'


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    category = models.CharField(
        max_length=30,
        choices=NotificationCategory.choices,
        default=NotificationCategory.GENERAL,
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True, default='')
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Notification({self.recipient_id}, {self.category}, read={self.is_read})'
