import os

from django.conf import settings
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from mentor_assignments.models import MentorAssignment
from notifications.models import NotificationCategory
from notifications.services import notify_users

from .models import Submission, SubmissionFile, SubmissionStatus


def validate_uploaded_files(files):
    if not files:
        raise ValidationError({'files': 'Please attach at least one project file.'})

    allowed_exts = getattr(
        settings,
        'ALLOWED_SUBMISSION_EXTENSIONS',
        ['.pdf', '.docx', '.pptx', '.zip', '.txt', '.md'],
    )
    max_mb = getattr(settings, 'MAX_UPLOAD_SIZE_MB', 15)
    max_bytes = max_mb * 1024 * 1024

    for f in files:
        ext = os.path.splitext(f.name)[1].lower()
        if ext not in allowed_exts:
            raise ValidationError({
                'files': f'Unsupported file type "{ext}". Allowed formats: {", ".join(allowed_exts)}.'
            })
        if f.size > max_bytes:
            raise ValidationError({
                'files': f'File "{f.name}" exceeds maximum allowed size of {max_mb} MB.'
            })
        if f.size <= 0:
            raise ValidationError({'files': f'File "{f.name}" is empty.'})


@transaction.atomic
def create_submission(*, team, milestone, user, title, notes='', files=None):
    if not team.is_active:
        raise ValidationError({'team': 'Cannot submit work for an inactive or withdrawn team.'})
    if team.leader_id != user.id:
        raise PermissionDenied('Only the Team Leader can submit project work.')
    if milestone.cycle_id != team.cycle_id:
        raise ValidationError({'milestone': 'Selected milestone does not belong to your team cycle.'})
    if milestone.team_id and milestone.team_id != team.id:
        raise ValidationError({'milestone': 'Selected milestone is restricted to another team.'})

    validate_uploaded_files(files)

    latest_version = (
        Submission.objects.filter(team=team, milestone=milestone).aggregate(max_v=Max('version'))['max_v'] or 0
    )
    next_version = latest_version + 1

    submission = Submission.objects.create(
        team=team,
        milestone=milestone,
        submitted_by=user,
        version=next_version,
        title=title.strip() or f'{milestone.title} - v{next_version}',
        notes=notes.strip(),
        status=SubmissionStatus.SUBMITTED,
    )

    for f in files:
        SubmissionFile.objects.create(
            submission=submission,
            file=f,
            original_filename=os.path.basename(f.name)[:255],
            file_size=f.size,
            content_type=getattr(f, 'content_type', '') or '',
        )

    active_assignment = MentorAssignment.objects.filter(team=team, is_active=True).select_related('mentor').first()
    if active_assignment:
        notify_users(
            recipients=[active_assignment.mentor],
            category=NotificationCategory.SUBMISSION,
            title=f'New Submission v{next_version} from {team.name}',
            message=f'{team.name} uploaded v{next_version} for milestone "{milestone.title}".',
            link=f'/mentor/submissions',
        )

    return submission


@transaction.atomic
def review_submission(*, submission, mentor, new_status, mentor_feedback):
    if new_status not in (
        SubmissionStatus.UNDER_REVIEW,
        SubmissionStatus.REVISION_NEEDED,
        SubmissionStatus.APPROVED,
    ):
        raise ValidationError({'status': 'Invalid review status.'})

    if not MentorAssignment.objects.filter(team=submission.team, mentor=mentor, is_active=True).exists():
        raise PermissionDenied('Only the assigned active Mentor can review this team submission.')

    if new_status in (SubmissionStatus.REVISION_NEEDED, SubmissionStatus.APPROVED) and not mentor_feedback.strip():
        raise ValidationError({'mentor_feedback': 'Please provide review feedback for the team.'})

    submission.status = new_status
    submission.mentor_feedback = mentor_feedback.strip()
    submission.reviewed_by = mentor
    submission.reviewed_at = timezone.now()
    submission.save(update_fields=['status', 'mentor_feedback', 'reviewed_by', 'reviewed_at', 'updated_at'])

    team_students = [
        m.student for m in submission.team.members.filter(is_active=True).select_related('student')
    ]
    notify_users(
        recipients=team_students,
        category=NotificationCategory.FEEDBACK,
        title=f'Submission Feedback ({submission.milestone.title} v{submission.version})',
        message=f'Mentor {mentor.full_name} marked v{submission.version} as {new_status}: {mentor_feedback.strip()}',
        link='/student/submissions',
    )
    return submission
