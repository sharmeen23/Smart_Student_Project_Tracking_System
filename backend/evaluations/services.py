from decimal import Decimal

from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from mentor_assignments.models import MentorAssignment
from notifications.models import NotificationCategory
from notifications.services import notify_users
from teams.models import TeamMember

from .models import (
    Evaluation,
    EvaluationCategory,
    EvaluationCriteria,
    EvaluationHistory,
    EvaluationScore,
)

DEFAULT_CRITERIA_TEMPLATE = [
    # Team Evaluation: 60 marks
    (EvaluationCategory.TEAM, 'Functionality', 'Working implementation and core features', Decimal('25.00'), 1),
    (EvaluationCategory.TEAM, 'Innovation', 'Originality and problem-solving approach', Decimal('15.00'), 2),
    (EvaluationCategory.TEAM, 'Documentation', 'Report, architecture, and technical documentation', Decimal('10.00'), 3),
    (EvaluationCategory.TEAM, 'Presentation', 'Clarity, demo quality, and visual communication', Decimal('10.00'), 4),
    # Individual Evaluation: 40 marks
    (EvaluationCategory.INDIVIDUAL, 'Individual Contribution', 'Code, modules, and deliverables owned by student', Decimal('20.00'), 1),
    (EvaluationCategory.INDIVIDUAL, 'Technical Knowledge', 'Understanding of architecture, stack, and design', Decimal('10.00'), 2),
    (EvaluationCategory.INDIVIDUAL, 'Viva', 'Q&A defense and conceptual clarity', Decimal('10.00'), 3),
]


@transaction.atomic
def seed_default_criteria(*, cycle, coordinator):
    created = []
    for category, name, desc, max_marks, order in DEFAULT_CRITERIA_TEMPLATE:
        obj, was_created = EvaluationCriteria.objects.get_or_create(
            cycle=cycle,
            category=category,
            name=name,
            defaults={
                'description': desc,
                'max_marks': max_marks,
                'display_order': order,
                'is_active': True,
                'created_by': coordinator,
            },
        )
        if was_created:
            created.append(obj)
    return created


@transaction.atomic
def submit_evaluation(
    *,
    team,
    mentor,
    evaluation_type,
    scores_data,
    student=None,
    milestone=None,
    comments='',
    is_published=True,
):
    if not team.is_active:
        raise ValidationError({'team': 'Cannot evaluate an inactive or withdrawn team.'})

    if not MentorAssignment.objects.filter(team=team, mentor=mentor, is_active=True).exists():
        raise PermissionDenied('Only the assigned active Mentor can evaluate this team.')

    if milestone and milestone.cycle_id != team.cycle_id:
        raise ValidationError({'milestone': 'Milestone does not belong to this team cycle.'})

    if evaluation_type == EvaluationCategory.TEAM:
        if student is not None:
            raise ValidationError({'student': 'Team evaluations cannot target a single student.'})
    elif evaluation_type == EvaluationCategory.INDIVIDUAL:
        if student is None:
            raise ValidationError({'student': 'Student is required for individual evaluation.'})
        if not TeamMember.objects.filter(team=team, student=student, is_active=True).exists():
            raise ValidationError({'student': 'Selected student is not an active member of this team.'})
    else:
        raise ValidationError({'evaluation_type': 'Invalid evaluation type.'})

    if not scores_data:
        raise ValidationError({'scores': 'At least one criteria score is required.'})

    criteria_ids = [item['criteria'] for item in scores_data]
    if len(criteria_ids) != len(set(criteria_ids)):
        raise ValidationError({'scores': 'Duplicate criteria in scores payload.'})

    criteria_map = {
        c.id: c
        for c in EvaluationCriteria.objects.filter(
            id__in=criteria_ids,
            cycle=team.cycle,
            category=evaluation_type,
            is_active=True,
        )
    }
    if len(criteria_map) != len(criteria_ids):
        raise ValidationError({
            'scores': 'One or more criteria are invalid, inactive, or belong to a different cycle/category.'
        })

    total_marks = Decimal('0.00')
    max_total_marks = Decimal('0.00')
    validated_scores = []
    snapshot = []

    for item in scores_data:
        crit = criteria_map[item['criteria']]
        marks = Decimal(str(item['marks_awarded']))
        if marks < Decimal('0.00') or marks > crit.max_marks:
            raise ValidationError({
                'scores': f'Marks for "{crit.name}" must be between 0 and {crit.max_marks}.'
            })
        remarks = (item.get('remarks') or '').strip()
        total_marks += marks
        max_total_marks += crit.max_marks
        validated_scores.append((crit, marks, remarks))
        snapshot.append({
            'criteria_id': crit.id,
            'criteria_name': crit.name,
            'max_marks': float(crit.max_marks),
            'marks_awarded': float(marks),
            'remarks': remarks,
        })

    existing = Evaluation.objects.filter(
        team=team,
        evaluation_type=evaluation_type,
        student=student,
        milestone=milestone,
    ).first()

    if existing:
        existing.evaluator = mentor
        existing.total_marks = total_marks
        existing.max_total_marks = max_total_marks
        existing.comments = comments.strip()
        existing.is_published = is_published
        existing.version += 1
        existing.save()
        evaluation = existing
        evaluation.scores.all().delete()
    else:
        evaluation = Evaluation.objects.create(
            team=team,
            milestone=milestone,
            evaluator=mentor,
            evaluation_type=evaluation_type,
            student=student,
            total_marks=total_marks,
            max_total_marks=max_total_marks,
            comments=comments.strip(),
            is_published=is_published,
            version=1,
        )

    EvaluationScore.objects.bulk_create([
        EvaluationScore(
            evaluation=evaluation,
            criteria=crit,
            marks_awarded=marks,
            remarks=remarks,
        )
        for crit, marks, remarks in validated_scores
    ])

    EvaluationHistory.objects.create(
        evaluation=evaluation,
        version=evaluation.version,
        evaluator=mentor,
        total_marks=total_marks,
        max_total_marks=max_total_marks,
        comments=comments.strip(),
        is_published=is_published,
        scores_snapshot=snapshot,
    )

    if is_published:
        if evaluation_type == EvaluationCategory.TEAM:
            recipients = [
                m.student for m in team.members.filter(is_active=True).select_related('student')
            ]
            title = f'Team Evaluation Marks Published ({team.name})'
            msg = f'Mentor {mentor.full_name} published team marks: {total_marks}/{max_total_marks}.'
        else:
            recipients = [student]
            title = f'Individual Evaluation Marks Published ({team.name})'
            msg = f'Mentor {mentor.full_name} published your individual marks: {total_marks}/{max_total_marks}.'

        notify_users(
            recipients=recipients,
            category=NotificationCategory.EVALUATION,
            title=title,
            message=msg,
            link='/student/marks',
        )

    return evaluation
