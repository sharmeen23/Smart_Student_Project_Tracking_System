from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from accounts.models import User, UserRole
from mentor_assignments.models import MentorAssignment
from notifications.models import NotificationCategory
from notifications.services import notify_users
from registrations.models import ACTIVE_REGISTRATION_STATUSES, RegistrationMember

from .models import MembershipAction, TeamMember, TeamMembershipLog


@transaction.atomic
def modify_official_team_members(
    *,
    team,
    coordinator,
    add_student_ids=None,
    remove_student_ids=None,
    new_leader_id=None,
    reason='',
):
    if not team.is_active:
        raise ValidationError({'detail': 'Cannot edit members of an inactive or withdrawn team.'})
    if not reason.strip():
        raise ValidationError({'reason': 'Coordinator must record a reason for post-approval membership changes.'})

    add_ids = list(dict.fromkeys(add_student_ids or []))
    remove_ids = list(dict.fromkeys(remove_student_ids or []))
    overlap = set(add_ids) & set(remove_ids)
    if overlap:
        raise ValidationError({'detail': 'Cannot add and remove the same student simultaneously.'})

    active_members = {
        m.student_id: m
        for m in team.members.filter(is_active=True).select_related('student')
    }

    remaining_ids = [sid for sid in active_members.keys() if sid not in remove_ids]
    new_additions = [sid for sid in add_ids if sid not in active_members]
    final_ids = remaining_ids + new_additions

    cycle = team.cycle
    if len(final_ids) < cycle.min_team_size or len(final_ids) > cycle.max_team_size:
        raise ValidationError({
            'member_ids': (
                f'Official team size must remain between {cycle.min_team_size} and {cycle.max_team_size} '
                f'(resulting size: {len(final_ids)}).'
            )
        })

    # Validate newly added students
    added_users = []
    if new_additions:
        users = list(User.objects.filter(id__in=new_additions))
        if len(users) != len(new_additions):
            raise ValidationError({'add_student_ids': 'One or more students to add do not exist.'})
        for user in users:
            if user.role != UserRole.STUDENT or not user.is_active:
                raise ValidationError({'add_student_ids': f'{user.full_name} is not an active student.'})

        conflict_team = TeamMember.objects.filter(
            student_id__in=new_additions,
            team__cycle=cycle,
            team__is_active=True,
            is_active=True,
        ).exclude(team=team).select_related('student', 'team').first()
        if conflict_team:
            raise ValidationError({
                'add_student_ids': f'{conflict_team.student.full_name} is already in {conflict_team.team.name}.'
            })

        conflict_reg = RegistrationMember.objects.filter(
            student_id__in=new_additions,
            registration__cycle=cycle,
            registration__status__in=ACTIVE_REGISTRATION_STATUSES,
        ).exclude(registration=team.project.registration).select_related('student', 'registration').first()
        if conflict_reg:
            raise ValidationError({
                'add_student_ids': (
                    f'{conflict_reg.student.full_name} already belongs to registration '
                    f'"{conflict_reg.registration.title}".'
                )
            })
        added_users = users

    # Leader replacement check
    current_leader_id = team.leader_id
    target_leader_id = current_leader_id
    if current_leader_id in remove_ids:
        if not new_leader_id or new_leader_id not in final_ids:
            raise ValidationError({
                'new_leader_id': 'Removing the Team Leader requires appointing another active member as leader.'
            })
        target_leader_id = new_leader_id
    elif new_leader_id:
        if new_leader_id not in final_ids:
            raise ValidationError({'new_leader_id': 'New Team Leader must be an active member of the team.'})
        target_leader_id = new_leader_id

    now = timezone.now()
    clean_reason = reason.strip()

    # Deactivate removed members (never hard-delete academic history)
    removed_students = []
    for sid in remove_ids:
        if sid in active_members:
            tm = active_members[sid]
            tm.is_active = False
            tm.is_leader = False
            tm.left_at = now
            tm.change_reason = clean_reason
            tm.save(update_fields=['is_active', 'is_leader', 'left_at', 'change_reason'])
            TeamMembershipLog.objects.create(
                team=team,
                student=tm.student,
                action=MembershipAction.REMOVED,
                reason=clean_reason,
                changed_by=coordinator,
            )
            removed_students.append(tm.student)

    # Add new members
    for student in added_users:
        TeamMember.objects.create(
            team=team,
            student=student,
            is_leader=(student.id == target_leader_id),
            is_active=True,
            added_by=coordinator,
            change_reason=clean_reason,
        )
        TeamMembershipLog.objects.create(
            team=team,
            student=student,
            action=MembershipAction.ADDED,
            reason=clean_reason,
            changed_by=coordinator,
        )

    # Update leader if changed
    if target_leader_id != current_leader_id:
        team.members.filter(is_active=True).update(is_leader=False)
        new_leader_member = team.members.filter(is_active=True, student_id=target_leader_id).select_related('student').first()
        new_leader_member.is_leader = True
        new_leader_member.save(update_fields=['is_leader'])
        team.leader = new_leader_member.student
        team.save(update_fields=['leader', 'updated_at'])
        TeamMembershipLog.objects.create(
            team=team,
            student=new_leader_member.student,
            action=MembershipAction.LEADER_REPLACED,
            reason=clean_reason,
            changed_by=coordinator,
        )

    active_mentor = MentorAssignment.objects.filter(team=team, is_active=True).select_related('mentor').first()
    current_students = [m.student for m in team.members.filter(is_active=True).select_related('student')]
    recipients = current_students + removed_students + ([active_mentor.mentor] if active_mentor else [])
    notify_users(
        recipients=recipients,
        category=NotificationCategory.MEMBERSHIP,
        title=f'Team Membership Updated ({team.name})',
        message=f'Coordinator {coordinator.full_name} updated members for {team.name}. Reason: {clean_reason}',
        link='/student/project',
    )
    return team
