from django.conf import settings
from django.db import models
from django.db.models import Q


class MentorAssignment(models.Model):
    """Links one active Mentor to a Team while preserving historical assignments."""

    team = models.ForeignKey(
        'teams.Team',
        on_delete=models.PROTECT,
        related_name='mentor_assignments',
    )
    mentor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='mentor_assignments',
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='performed_mentor_assignments',
    )
    is_active = models.BooleanField(default=True, db_index=True)
    notes = models.TextField(blank=True, default='')
    assigned_at = models.DateTimeField(auto_now_add=True)
    unassigned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-assigned_at']
        constraints = [
            models.UniqueConstraint(
                fields=['team'],
                condition=Q(is_active=True),
                name='uniq_active_mentor_per_team',
            ),
        ]

    def __str__(self):
        return f'{self.mentor.full_name} -> {self.team.name} (active={self.is_active})'
