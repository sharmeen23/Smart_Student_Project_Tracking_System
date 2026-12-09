from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from accounts.models import UserRole
from notifications.models import NotificationCategory
from notifications.services import notify_users

from .models import MentorAssignment


@transaction.atomic
def assign_mentor(*, team, mentor, coordinator, notes=''):
    if not team.is_active:
        raise ValidationError({'team': 'Cannot assign a mentor to an inactive or withdrawn team.'})
    if mentor.role != UserRole.MENTOR or not mentor.is_active:
        raise ValidationError({'mentor': 'Selected user must be an active Mentor.'})

    current = MentorAssignment.objects.filter(team=team, is_active=True).select_related('mentor').first()
    if current and current.mentor_id == mentor.id:
        current.notes = notes.strip()
        current.assigned_by = coordinator
        current.save(update_fields=['notes', 'assigned_by'])
        return current

    now = timezone.now()
    if current:
        old_mentor = current.mentor
        current.is_active = False
        current.unassigned_at = now
        current.save(update_fields=['is_active', 'unassigned_at'])
        notify_users(
            recipients=[old_mentor],
            category=NotificationCategory.MENTOR,
            title='Team Reassigned',
            message=f'You are no longer the active mentor for {team.name} ({team.project.title}).',
            link='/mentor/teams',
        )

    assignment = MentorAssignment.objects.create(
        team=team,
        mentor=mentor,
        assigned_by=coordinator,
        is_active=True,
        notes=notes.strip(),
    )

    team_students = [m.student for m in team.members.filter(is_active=True).select_related('student')]
    notify_users(
        recipients=[mentor],
        category=NotificationCategory.MENTOR,
        title='New Team Assigned',
        message=f'You have been assigned as Mentor for {team.name}: "{team.project.title}".',
        link=f'/mentor/teams/{team.id}',
    )
    notify_users(
        recipients=team_students,
        category=NotificationCategory.MENTOR,
        title='Mentor Assigned to Your Team',
        message=f'{mentor.full_name} has been assigned as your team mentor for "{team.project.title}".',
        link='/student/project',
    )
    return assignment


@transaction.atomic
def unassign_mentor(*, assignment, coordinator):
    if not assignment.is_active:
        raise ValidationError({'detail': 'Mentor assignment is already inactive.'})
    assignment.is_active = False
    assignment.unassigned_at = timezone.now()
    assignment.save(update_fields=['is_active', 'unassigned_at'])

    team = assignment.team
    team_students = [m.student for m in team.members.filter(is_active=True).select_related('student')]
    notify_users(
        recipients=[assignment.mentor],
        category=NotificationCategory.MENTOR,
        title='Mentor Unassigned',
        message=f'You were unassigned from {team.name} ({team.project.title}).',
        link='/mentor/teams',
    )
    notify_users(
        recipients=team_students,
        category=NotificationCategory.MENTOR,
        title='Team Mentor Unassigned',
        message=f'Your team {team.name} currently has no active mentor assigned.',
        link='/student/project',
    )
    return assignment
