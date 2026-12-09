from django.db import models


class ProjectStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'Active'
    COMPLETED = 'COMPLETED', 'Completed'
    WITHDRAWN = 'WITHDRAWN', 'Withdrawn'


class Project(models.Model):
    """Official approved academic project created upon Coordinator approval."""

    registration = models.OneToOneField(
        'registrations.ProjectRegistration',
        on_delete=models.PROTECT,
        related_name='project',
    )
    cycle = models.ForeignKey(
        'project_cycles.ProjectCycle',
        on_delete=models.PROTECT,
        related_name='projects',
    )
    title = models.CharField(max_length=255)
    domain = models.CharField(max_length=120)
    problem_statement = models.TextField()
    abstract = models.TextField()
    proposed_solution = models.TextField()
    tech_stack = models.CharField(max_length=500)
    status = models.CharField(
        max_length=20,
        choices=ProjectStatus.choices,
        default=ProjectStatus.ACTIVE,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.status})'
