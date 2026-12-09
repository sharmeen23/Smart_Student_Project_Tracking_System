from django.conf import settings
from django.db import models
from django.db.models import Q


class Team(models.Model):
    """Official team formed when a registration is approved."""

    project = models.OneToOneField(
        'projects.Project',
        on_delete=models.PROTECT,
        related_name='team',
    )
    cycle = models.ForeignKey(
        'project_cycles.ProjectCycle',
        on_delete=models.PROTECT,
        related_name='teams',
    )
    name = models.CharField(max_length=120)
    leader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='led_teams',
    )
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} - {self.project.title}'


class TeamMember(models.Model):
    """Official team membership with soft-deactivation to preserve academic history."""

    team = models.ForeignKey(Team, on_delete=models.PROTECT, related_name='members')
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='team_memberships',
    )
    is_leader = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True, db_index=True)
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='added_team_members',
    )
    change_reason = models.TextField(blank=True, default='')
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-is_leader', 'joined_at']
        constraints = [
            models.UniqueConstraint(
                fields=['team', 'student'],
                condition=Q(is_active=True),
                name='uniq_active_team_student',
            ),
        ]

    def __str__(self):
        return f'{self.student.full_name} in {self.team.name} (active={self.is_active})'


class MembershipAction(models.TextChoices):
    ADDED = 'ADDED', 'Added'
    REMOVED = 'REMOVED', 'Removed'
    LEADER_ASSIGNED = 'LEADER_ASSIGNED', 'Leader Assigned'
    LEADER_REPLACED = 'LEADER_REPLACED', 'Leader Replaced'


class TeamMembershipLog(models.Model):
    """Audit log of every post-approval team membership change."""

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='membership_logs')
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='team_membership_logs',
    )
    action = models.CharField(max_length=30, choices=MembershipAction.choices)
    reason = models.TextField()
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='performed_membership_changes',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
