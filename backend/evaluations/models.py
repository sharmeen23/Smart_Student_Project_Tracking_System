from django.conf import settings
from django.db import models


class EvaluationCategory(models.TextChoices):
    TEAM = 'TEAM', 'Team Evaluation'
    INDIVIDUAL = 'INDIVIDUAL', 'Individual Evaluation'


class EvaluationCriteria(models.Model):
    """Coordinator-defined evaluation rubric criteria per project cycle and category."""

    cycle = models.ForeignKey(
        'project_cycles.ProjectCycle',
        on_delete=models.PROTECT,
        related_name='evaluation_criteria',
    )
    category = models.CharField(max_length=20, choices=EvaluationCategory.choices, db_index=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default='')
    max_marks = models.DecimalField(max_digits=6, decimal_places=2)
    display_order = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_criteria',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category', 'display_order', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['cycle', 'category', 'name'],
                name='uniq_cycle_category_criteria_name',
            ),
        ]

    def __str__(self):
        return f'{self.cycle.name} [{self.category}] {self.name} ({self.max_marks})'


class Evaluation(models.Model):
    """Team or Individual evaluation submitted by the assigned Mentor."""

    team = models.ForeignKey(
        'teams.Team',
        on_delete=models.PROTECT,
        related_name='evaluations',
    )
    milestone = models.ForeignKey(
        'milestones.Milestone',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='evaluations',
    )
    evaluator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='given_evaluations',
    )
    evaluation_type = models.CharField(max_length=20, choices=EvaluationCategory.choices, db_index=True)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='individual_evaluations',
    )
    total_marks = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    max_total_marks = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    comments = models.TextField(blank=True, default='')
    is_published = models.BooleanField(default=True, db_index=True)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-created_at']

    def __str__(self):
        target = self.student.full_name if self.student else self.team.name
        return f'{self.evaluation_type} Eval: {target} ({self.total_marks}/{self.max_total_marks})'


class EvaluationScore(models.Model):
    """Marks awarded per criterion inside an Evaluation."""

    evaluation = models.ForeignKey(
        Evaluation,
        on_delete=models.CASCADE,
        related_name='scores',
    )
    criteria = models.ForeignKey(
        EvaluationCriteria,
        on_delete=models.PROTECT,
        related_name='scores',
    )
    marks_awarded = models.DecimalField(max_digits=6, decimal_places=2)
    remarks = models.CharField(max_length=300, blank=True, default='')

    class Meta:
        ordering = ['criteria__display_order', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['evaluation', 'criteria'],
                name='uniq_evaluation_criteria_score',
            ),
        ]


class EvaluationHistory(models.Model):
    """Immutable audit snapshot preserving every evaluation revision."""

    evaluation = models.ForeignKey(
        Evaluation,
        on_delete=models.CASCADE,
        related_name='history',
    )
    version = models.PositiveIntegerField()
    evaluator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='evaluation_history_entries',
    )
    total_marks = models.DecimalField(max_digits=7, decimal_places=2)
    max_total_marks = models.DecimalField(max_digits=7, decimal_places=2)
    comments = models.TextField(blank=True, default='')
    is_published = models.BooleanField()
    scores_snapshot = models.JSONField(default=list)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-version', '-recorded_at']
