from django.conf import settings
from django.db import models


class Milestone(models.Model):
    """Academic project milestone and submission deadline defined by Coordinator."""

    cycle = models.ForeignKey(
        'project_cycles.ProjectCycle',
        on_delete=models.PROTECT,
        related_name='milestones',
    )
    team = models.ForeignKey(
        'teams.Team',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='custom_milestones',
        help_text='Optional specific team; leave blank to apply to all teams in the cycle.',
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    due_date = models.DateTimeField(db_index=True)
    weightage = models.PositiveSmallIntegerField(default=0)
    order = models.PositiveSmallIntegerField(default=1)
    is_mandatory = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_milestones',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'due_date']

    def __str__(self):
        return f'{self.title} ({self.cycle.name})'
