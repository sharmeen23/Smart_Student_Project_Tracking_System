from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from accounts.models import User, UserRole
from notifications.models import NotificationCategory
from notifications.services import notify_users
from projects.models import Project, ProjectStatus
from teams.models import MembershipAction, Team, TeamMember, TeamMembershipLog

from .models import (
    ACTIVE_REGISTRATION_STATUSES,
    EDITABLE_REGISTRATION_STATUSES,
    ProjectRegistration,
    RegistrationMember,
    RegistrationReview,
    RegistrationStatus,
    ReviewAction,
    WithdrawalRequest,
    WithdrawalStatus,
)


def _get_coordinators():
    return list(User.objects.filter(role=UserRole.COORDINATOR, is_active=True))


def _get_registration_students(registration):
    return [m.student for m in registration.members.select_related('student').all()]


def validate_students_eligible(*, student_ids, cycle, exclude_registration_id=None):
    unique_ids = list(dict.fromkeys(student_ids))
    students = list(User.objects.filter(id__in=unique_ids))
    if len(students) != len(unique_ids):
        raise ValidationError({'member_ids': 'One or more selected students do not exist.'})

    by_id = {s.id: s for s in students}
    for sid in unique_ids:
        student = by_id[sid]
        if student.role != UserRole.STUDENT or not student.is_active:
            raise ValidationError({
                'member_ids': f'{student.full_name} ({student.email}) is not an active student account.'
            })

    conflict_reg_qs = RegistrationMember.objects.filter(
        student_id__in=unique_ids,
        registration__cycle=cycle,
        registration__status__in=ACTIVE_REGISTRATION_STATUSES,
    )
    if exclude_registration_id:
        conflict_reg_qs = conflict_reg_qs.exclude(registration_id=exclude_registration_id)

    conflict_reg = conflict_reg_qs.select_related('student', 'registration').first()
    if conflict_reg:
        raise ValidationError({
            'member_ids': (
                f'{conflict_reg.student.full_name} ({conflict_reg.student.enrollment_number or conflict_reg.student.email}) '
                f'is already part of registration "{conflict_reg.registration.title}" in this cycle.'
            )
        })

    conflict_team = TeamMember.objects.filter(
        student_id__in=unique_ids,
        team__cycle=cycle,
        team__is_active=True,
        is_active=True,
    ).select_related('student', 'team').first()
    if conflict_team:
        raise ValidationError({
            'member_ids': (
                f'{conflict_team.student.full_name} is already an active member of team "{conflict_team.team.name}".'
            )
        })

    return [by_id[sid] for sid in unique_ids]


@transaction.atomic
def create_registration(*, leader, cycle, validated_data, member_ids=None, submit=False):
    if not cycle.is_active:
        raise ValidationError({'cycle': 'Selected project cycle is not active.'})
    if not cycle.is_registration_open:
        raise ValidationError({'cycle': 'Registration window for this project cycle is currently closed.'})

    raw_ids = list(member_ids or [])
    if leader.id not in raw_ids:
        raw_ids.insert(0, leader.id)
    unique_ids = list(dict.fromkeys(raw_ids))

    if len(unique_ids) > cycle.max_team_size:
        raise ValidationError({
            'member_ids': f'Team size cannot exceed {cycle.max_team_size} members for this cycle.'
        })
    if submit and len(unique_ids) < cycle.min_team_size:
        raise ValidationError({
            'member_ids': f'At least {cycle.min_team_size} members are required to submit.'
        })

    students = validate_students_eligible(student_ids=unique_ids, cycle=cycle)

    now = timezone.now()
    registration = ProjectRegistration.objects.create(
        cycle=cycle,
        leader=leader,
        title=validated_data['title'].strip(),
        domain=validated_data['domain'].strip(),
        problem_statement=validated_data['problem_statement'].strip(),
        abstract=validated_data['abstract'].strip(),
        proposed_solution=validated_data['proposed_solution'].strip(),
        tech_stack=validated_data['tech_stack'].strip(),
        status=RegistrationStatus.PENDING if submit else RegistrationStatus.DRAFT,
        submitted_at=now if submit else None,
    )

    RegistrationMember.objects.bulk_create([
        RegistrationMember(
            registration=registration,
            student=student,
            is_leader=(student.id == leader.id),
            added_by=leader,
        )
        for student in students
    ])

    if submit:
        RegistrationReview.objects.create(
            registration=registration,
            reviewer=leader,
            action=ReviewAction.SUBMITTED,
            comments='Initial team registration submitted.',
        )
        notify_users(
            recipients=_get_coordinators(),
            category=NotificationCategory.REGISTRATION,
            title='New Team Registration Submitted',
            message=f'"{registration.title}" was submitted by {leader.full_name} for {cycle.name}.',
            link='/coordinator/registrations',
        )
        notify_users(
            recipients=[s for s in students if s.id != leader.id],
            category=NotificationCategory.REGISTRATION,
            title='Added to Project Registration',
            message=f'You were included in "{registration.title}" led by {leader.full_name}.',
            link='/student/registrations',
        )

    return registration


@transaction.atomic
def update_registration_proposal(*, registration, actor, validated_data, member_ids=None):
    if registration.status not in EDITABLE_REGISTRATION_STATUSES:
        raise ValidationError({'detail': f'Cannot edit proposal in {registration.status} status.'})

    if actor.role == UserRole.STUDENT and registration.leader_id != actor.id:
        raise PermissionDenied('Only the Team Leader or Coordinator can edit the proposal.')

    for field in ('title', 'domain', 'problem_statement', 'abstract', 'proposed_solution', 'tech_stack'):
        if field in validated_data:
            val = validated_data[field]
            setattr(registration, field, val.strip() if isinstance(val, str) else val)
    registration.save()

    if member_ids is not None:
        raw_ids = list(member_ids)
        if registration.leader_id not in raw_ids:
            raw_ids.insert(0, registration.leader_id)
        unique_ids = list(dict.fromkeys(raw_ids))
        if len(unique_ids) > registration.cycle.max_team_size:
            raise ValidationError({
                'member_ids': f'Team size cannot exceed {registration.cycle.max_team_size} members.'
            })
        if registration.status in (RegistrationStatus.PENDING, RegistrationStatus.RESUBMITTED) and (
            len(unique_ids) < registration.cycle.min_team_size
        ):
            raise ValidationError({
                'member_ids': f'Submitted registrations require at least {registration.cycle.min_team_size} members.'
            })
        students = validate_students_eligible(
            student_ids=unique_ids,
            cycle=registration.cycle,
            exclude_registration_id=registration.id,
        )
        registration.members.all().delete()
        RegistrationMember.objects.bulk_create([
            RegistrationMember(
                registration=registration,
                student=student,
                is_leader=(student.id == registration.leader_id),
                added_by=actor,
            )
            for student in students
        ])

    return registration


@transaction.atomic
def submit_registration(*, registration, leader):
    if registration.leader_id != leader.id:
        raise PermissionDenied('Only the Team Leader can submit this registration.')

    if registration.status not in (RegistrationStatus.DRAFT, RegistrationStatus.REVISION_REQUESTED):
        raise ValidationError({'detail': f'Registration in status {registration.status} cannot be submitted.'})

    cycle = registration.cycle
    if not cycle.is_active:
        raise ValidationError({'detail': 'Project cycle is no longer active.'})
    if registration.status == RegistrationStatus.DRAFT and not cycle.is_registration_open:
        raise ValidationError({'detail': 'Registration window for this cycle is closed.'})

    member_count = registration.members.count()
    if member_count < cycle.min_team_size or member_count > cycle.max_team_size:
        raise ValidationError({
            'member_ids': (
                f'Team must have between {cycle.min_team_size} and {cycle.max_team_size} members '
                f'(currently {member_count}).'
            )
        })

    student_ids = list(registration.members.values_list('student_id', flat=True))
    validate_students_eligible(
        student_ids=student_ids,
        cycle=cycle,
        exclude_registration_id=registration.id,
    )

    is_resubmit = registration.status == RegistrationStatus.REVISION_REQUESTED
    registration.status = RegistrationStatus.RESUBMITTED if is_resubmit else RegistrationStatus.PENDING
    registration.submitted_at = timezone.now()
    registration.save(update_fields=['status', 'submitted_at', 'updated_at'])

    action = ReviewAction.RESUBMITTED if is_resubmit else ReviewAction.SUBMITTED
    RegistrationReview.objects.create(
        registration=registration,
        reviewer=leader,
        action=action,
        comments='Resubmitted after requested revisions.' if is_resubmit else 'Submitted for coordinator review.',
    )

    notify_users(
        recipients=_get_coordinators(),
        category=NotificationCategory.REGISTRATION,
        title='Registration Resubmitted' if is_resubmit else 'Registration Submitted',
        message=f'"{registration.title}" was {"resubmitted" if is_resubmit else "submitted"} by {leader.full_name}.',
        link='/coordinator/registrations',
    )
    return registration


@transaction.atomic
def edit_registration_members(
    *,
    registration,
    actor,
    add_student_ids=None,
    remove_student_ids=None,
    new_leader_id=None,
    reason='',
):
    if registration.status not in EDITABLE_REGISTRATION_STATUSES:
        raise ValidationError({
            'detail': 'Members cannot be edited after approval or termination from the registration endpoint.'
        })

    is_coordinator = actor.role == UserRole.COORDINATOR
    if not is_coordinator and registration.leader_id != actor.id:
        raise PermissionDenied('Only the Team Leader or Coordinator can edit team members.')

    if is_coordinator and not reason.strip():
        raise ValidationError({'reason': 'Coordinator must provide a reason for membership changes.'})

    add_ids = list(dict.fromkeys(add_student_ids or []))
    remove_ids = list(dict.fromkeys(remove_student_ids or []))

    current_members = {m.student_id: m for m in registration.members.select_related('student')}
    final_ids = [sid for sid in current_members.keys() if sid not in remove_ids]
    for sid in add_ids:
        if sid not in final_ids:
            final_ids.append(sid)

    if not final_ids:
        raise ValidationError({'member_ids': 'A registration must have at least one member.'})

    # Leader handling
    leader_id = registration.leader_id
    if leader_id in remove_ids:
        if not is_coordinator:
            raise ValidationError({'remove_student_ids': 'Team Leader cannot remove themselves before approval.'})
        if not new_leader_id or new_leader_id not in final_ids:
            raise ValidationError({'new_leader_id': 'Select an active remaining member as the new Team Leader.'})
        leader_id = new_leader_id
    elif new_leader_id and is_coordinator:
        if new_leader_id not in final_ids:
            raise ValidationError({'new_leader_id': 'New Team Leader must be a member of the team.'})
        leader_id = new_leader_id

    cycle = registration.cycle
    if len(final_ids) > cycle.max_team_size:
        raise ValidationError({'member_ids': f'Team size cannot exceed {cycle.max_team_size} members.'})
    if registration.status in (RegistrationStatus.PENDING, RegistrationStatus.RESUBMITTED) and (
        len(final_ids) < cycle.min_team_size
    ):
        raise ValidationError({'member_ids': f'Team size must be at least {cycle.min_team_size} members.'})

    students = validate_students_eligible(
        student_ids=final_ids,
        cycle=cycle,
        exclude_registration_id=registration.id,
    )

    registration.members.all().delete()
    RegistrationMember.objects.bulk_create([
        RegistrationMember(
            registration=registration,
            student=student,
            is_leader=(student.id == leader_id),
            added_by=actor,
        )
        for student in students
    ])

    if registration.leader_id != leader_id:
        registration.leader_id = leader_id
        registration.save(update_fields=['leader', 'updated_at'])

    if is_coordinator or reason.strip():
        RegistrationReview.objects.create(
            registration=registration,
            reviewer=actor,
            action=ReviewAction.MEMBERS_EDITED,
            comments=reason.strip() or 'Team members updated.',
        )

    affected_users = list(students) + [m.student for sid, m in current_members.items() if sid in remove_ids]
    notify_users(
        recipients=affected_users,
        category=NotificationCategory.MEMBERSHIP,
        title='Registration Team Membership Updated',
        message=f'Membership for "{registration.title}" was updated by {actor.full_name}.'
        + (f' Reason: {reason.strip()}' if reason.strip() else ''),
        link='/student/registrations',
    )
    return registration


@transaction.atomic
def request_revision(*, registration, coordinator, comments):
    if registration.status not in (RegistrationStatus.PENDING, RegistrationStatus.RESUBMITTED):
        raise ValidationError({'detail': 'Revision can only be requested for PENDING or RESUBMITTED registrations.'})
    if not comments.strip():
        raise ValidationError({'comments': 'Please provide revision comments.'})

    registration.status = RegistrationStatus.REVISION_REQUESTED
    registration.save(update_fields=['status', 'updated_at'])

    RegistrationReview.objects.create(
        registration=registration,
        reviewer=coordinator,
        action=ReviewAction.REVISION_REQUESTED,
        comments=comments.strip(),
    )

    notify_users(
        recipients=_get_registration_students(registration),
        category=NotificationCategory.REVISION,
        title='Revision Requested for Registration',
        message=f'Coordinator requested revisions for "{registration.title}": {comments.strip()}',
        link='/student/registrations',
    )
    return registration


@transaction.atomic
def reject_registration(*, registration, coordinator, comments):
    if registration.status not in (
        RegistrationStatus.PENDING,
        RegistrationStatus.RESUBMITTED,
        RegistrationStatus.REVISION_REQUESTED,
    ):
        raise ValidationError({'detail': f'Cannot reject registration in {registration.status} status.'})
    if not comments.strip():
        raise ValidationError({'comments': 'Please provide a rejection reason.'})

    registration.status = RegistrationStatus.REJECTED
    registration.save(update_fields=['status', 'updated_at'])

    RegistrationReview.objects.create(
        registration=registration,
        reviewer=coordinator,
        action=ReviewAction.REJECTED,
        comments=comments.strip(),
    )

    notify_users(
        recipients=_get_registration_students(registration),
        category=NotificationCategory.REGISTRATION,
        title='Project Registration Rejected',
        message=f'"{registration.title}" was rejected: {comments.strip()}',
        link='/student/registrations',
    )
    return registration


@transaction.atomic
def approve_registration(*, registration, coordinator, comments=''):
    if registration.status not in (RegistrationStatus.PENDING, RegistrationStatus.RESUBMITTED):
        raise ValidationError({'detail': 'Only PENDING or RESUBMITTED registrations can be approved.'})

    if Project.objects.filter(registration=registration).exists():
        raise ValidationError({'detail': 'A project already exists for this registration.'})

    cycle = registration.cycle
    if not cycle.is_active:
        raise ValidationError({'detail': 'Cannot approve registration for an inactive project cycle.'})

    members = list(registration.members.select_related('student').all())
    if len(members) < cycle.min_team_size or len(members) > cycle.max_team_size:
        raise ValidationError({
            'detail': (
                f'Team size ({len(members)}) violates cycle bounds '
                f'({cycle.min_team_size}–{cycle.max_team_size}).'
            )
        })

    student_ids = [m.student_id for m in members]
    validate_students_eligible(
        student_ids=student_ids,
        cycle=cycle,
        exclude_registration_id=registration.id,
    )

    project = Project.objects.create(
        registration=registration,
        cycle=cycle,
        title=registration.title,
        domain=registration.domain,
        problem_statement=registration.problem_statement,
        abstract=registration.abstract,
        proposed_solution=registration.proposed_solution,
        tech_stack=registration.tech_stack,
        status=ProjectStatus.ACTIVE,
    )

    team = Team.objects.create(
        project=project,
        cycle=cycle,
        name=f'Team-{cycle.id}-{registration.id:03d}',
        leader=registration.leader,
        is_active=True,
    )

    TeamMember.objects.bulk_create([
        TeamMember(
            team=team,
            student=member.student,
            is_leader=(member.student_id == registration.leader_id),
            is_active=True,
            added_by=coordinator,
            change_reason='Initial approval from registration',
        )
        for member in members
    ])

    TeamMembershipLog.objects.bulk_create([
        TeamMembershipLog(
            team=team,
            student=member.student,
            action=MembershipAction.LEADER_ASSIGNED if member.student_id == registration.leader_id else MembershipAction.ADDED,
            reason='Approved registration converted to official team',
            changed_by=coordinator,
        )
        for member in members
    ])

    registration.status = RegistrationStatus.APPROVED
    registration.approved_at = timezone.now()
    registration.save(update_fields=['status', 'approved_at', 'updated_at'])

    RegistrationReview.objects.create(
        registration=registration,
        reviewer=coordinator,
        action=ReviewAction.APPROVED,
        comments=comments.strip() or 'Registration approved and official project/team created.',
    )

    notify_users(
        recipients=[m.student for m in members],
        category=NotificationCategory.REGISTRATION,
        title='Project Registration Approved',
        message=f'Congratulations! "{project.title}" has been approved as {team.name}.',
        link='/student/project',
    )
    return registration, project, team


@transaction.atomic
def withdraw_registration(*, registration, actor, reason):
    if not reason.strip():
        raise ValidationError({'reason': 'A withdrawal reason is required.'})

    if registration.status == RegistrationStatus.WITHDRAWN:
        raise ValidationError({'detail': 'Registration is already withdrawn.'})
    if registration.status == RegistrationStatus.REJECTED:
        raise ValidationError({'detail': 'Rejected registrations cannot be withdrawn.'})

    is_coordinator = actor.role == UserRole.COORDINATOR
    if not is_coordinator:
        if registration.leader_id != actor.id:
            raise PermissionDenied('Only the Team Leader or Coordinator can withdraw a registration.')
        if registration.status == RegistrationStatus.APPROVED:
            raise ValidationError({
                'detail': 'Approved registrations require submitting a formal withdrawal request.'
            })

    now = timezone.now()
    was_approved = registration.status == RegistrationStatus.APPROVED

    registration.status = RegistrationStatus.WITHDRAWN
    registration.withdrawn_at = now
    registration.withdrawal_reason = reason.strip()
    registration.save(update_fields=['status', 'withdrawn_at', 'withdrawal_reason', 'updated_at'])

    RegistrationReview.objects.create(
        registration=registration,
        reviewer=actor,
        action=ReviewAction.WITHDRAWN,
        comments=reason.strip(),
    )

    recipients = _get_registration_students(registration)
    if was_approved and hasattr(registration, 'project'):
        project = registration.project
        project.status = ProjectStatus.WITHDRAWN
        project.save(update_fields=['status', 'updated_at'])
        if hasattr(project, 'team'):
            team = project.team
            team.is_active = False
            team.save(update_fields=['is_active', 'updated_at'])
            active_members = list(team.members.filter(is_active=True).select_related('student'))
            for tm in active_members:
                tm.is_active = False
                tm.left_at = now
                tm.change_reason = f'Project withdrawn: {reason.strip()}'
                tm.save(update_fields=['is_active', 'left_at', 'change_reason'])
                TeamMembershipLog.objects.create(
                    team=team,
                    student=tm.student,
                    action=MembershipAction.REMOVED,
                    reason=f'Project withdrawn: {reason.strip()}',
                    changed_by=actor,
                )
            recipients.extend([tm.student for tm in active_members])

    notify_users(
        recipients=recipients,
        category=NotificationCategory.WITHDRAWAL,
        title='Project Registration Withdrawn',
        message=f'"{registration.title}" was withdrawn. Reason: {reason.strip()}',
        link='/student/registrations',
    )
    return registration


@transaction.atomic
def create_withdrawal_request(*, registration, actor, reason):
    if not reason.strip():
        raise ValidationError({'reason': 'Please provide a reason for withdrawal.'})
    if registration.status != RegistrationStatus.APPROVED:
        raise ValidationError({'detail': 'Withdrawal requests apply only to approved projects.'})

    project = getattr(registration, 'project', None)
    team_leader_id = project.team.leader_id if (project and hasattr(project, 'team')) else registration.leader_id
    if actor.id not in (registration.leader_id, team_leader_id):
        raise PermissionDenied('Only the Team Leader can request withdrawal for an approved project.')

    if WithdrawalRequest.objects.filter(registration=registration, status=WithdrawalStatus.PENDING).exists():
        raise ValidationError({'detail': 'A pending withdrawal request already exists for this project.'})

    req = WithdrawalRequest.objects.create(
        registration=registration,
        project=project,
        requested_by=actor,
        reason=reason.strip(),
    )
    notify_users(
        recipients=_get_coordinators(),
        category=NotificationCategory.WITHDRAWAL,
        title='New Project Withdrawal Request',
        message=f'{actor.full_name} requested withdrawal for "{registration.title}".',
        link='/coordinator/withdrawals',
    )
    return req


@transaction.atomic
def review_withdrawal_request(*, withdrawal_request, coordinator, decision, review_note=''):
    if withdrawal_request.status != WithdrawalStatus.PENDING:
        raise ValidationError({'detail': 'This withdrawal request has already been processed.'})
    if decision not in (WithdrawalStatus.APPROVED, WithdrawalStatus.REJECTED):
        raise ValidationError({'decision': 'Decision must be APPROVED or REJECTED.'})

    now = timezone.now()
    withdrawal_request.status = decision
    withdrawal_request.reviewed_by = coordinator
    withdrawal_request.review_note = review_note.strip()
    withdrawal_request.reviewed_at = now
    withdrawal_request.save(update_fields=['status', 'reviewed_by', 'review_note', 'reviewed_at'])

    registration = withdrawal_request.registration
    if decision == WithdrawalStatus.APPROVED:
        withdraw_registration(
            registration=registration,
            actor=coordinator,
            reason=withdrawal_request.reason,
        )
    else:
        notify_users(
            recipients=_get_registration_students(registration),
            category=NotificationCategory.WITHDRAWAL,
            title='Withdrawal Request Rejected',
            message=f'Your withdrawal request for "{registration.title}" was rejected.'
            + (f' Note: {review_note.strip()}' if review_note.strip() else ''),
            link='/student/project',
        )
    return withdrawal_request
