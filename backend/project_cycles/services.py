"""Project cycle deletion.

Most records that hang off a cycle use on_delete=PROTECT so that academic data is never
removed by accident. Deleting a cycle therefore removes its dependent records explicitly,
children first, inside one transaction.
"""

from django.db import transaction
from django.db.models import Q

from evaluations.models import Evaluation, EvaluationCriteria, EvaluationScore
from mentor_assignments.models import MentorAssignment
from milestones.models import Milestone
from projects.models import Project
from registrations.models import ProjectRegistration, WithdrawalRequest
from submissions.models import Submission, SubmissionFile
from teams.models import Team, TeamMember

from .models import ProjectCycle


def get_cycle_related_counts(cycle: ProjectCycle) -> dict:
    teams = Team.objects.filter(cycle=cycle)
    return {
        'registrations': ProjectRegistration.objects.filter(cycle=cycle).count(),
        'projects': Project.objects.filter(cycle=cycle).count(),
        'teams': teams.count(),
        'milestones': Milestone.objects.filter(cycle=cycle).count(),
        'submissions': Submission.objects.filter(Q(team__in=teams) | Q(milestone__cycle=cycle)).distinct().count(),
        'evaluations': Evaluation.objects.filter(team__in=teams).count(),
        'evaluation_criteria': EvaluationCriteria.objects.filter(cycle=cycle).count(),
        'mentor_assignments': MentorAssignment.objects.filter(team__in=teams).count(),
    }


def cycle_has_related_data(cycle: ProjectCycle) -> bool:
    return any(get_cycle_related_counts(cycle).values())


def delete_cycle_with_related(cycle: ProjectCycle) -> dict:
    """Delete a cycle and everything that belongs to it. Returns the counts that were removed."""
    counts = get_cycle_related_counts(cycle)
    stored_files = []

    with transaction.atomic():
        teams = Team.objects.filter(cycle=cycle)
        registrations = ProjectRegistration.objects.filter(cycle=cycle)
        projects = Project.objects.filter(cycle=cycle)
        milestones = Milestone.objects.filter(cycle=cycle)
        criteria = EvaluationCriteria.objects.filter(cycle=cycle)

        # Evaluations (scores + history cascade), plus any stray scores on this cycle's criteria
        Evaluation.objects.filter(team__in=teams).delete()
        EvaluationScore.objects.filter(criteria__in=criteria).delete()

        # Submissions (files cascade); remember stored files so they can be removed from disk
        submissions = Submission.objects.filter(Q(team__in=teams) | Q(milestone__in=milestones))
        stored_files = [
            f.file for f in SubmissionFile.objects.filter(submission__in=submissions) if f.file
        ]
        submissions.delete()

        MentorAssignment.objects.filter(team__in=teams).delete()
        TeamMember.objects.filter(team__in=teams).delete()  # membership logs cascade with team
        milestones.delete()
        criteria.delete()
        teams.delete()

        WithdrawalRequest.objects.filter(
            Q(registration__in=registrations) | Q(project__in=projects)
        ).delete()
        projects.delete()
        registrations.delete()  # members + reviews cascade
        cycle.delete()

        def _remove_files():
            for stored in stored_files:
                try:
                    stored.storage.delete(stored.name)
                except Exception:
                    pass

        transaction.on_commit(_remove_files)

    return counts
