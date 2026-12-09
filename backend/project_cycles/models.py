from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class ProjectCycle(models.Model):
    """Academic project cycle with registration dates and custom team size rules."""

    name = models.CharField(max_length=150)
    academic_year = models.CharField(max_length=30)
    semester = models.CharField(max_length=40)
    description = models.TextField(blank=True, default='')
    registration_start = models.DateTimeField()
    registration_end = models.DateTimeField()
    min_team_size = models.PositiveSmallIntegerField(default=2)
    max_team_size = models.PositiveSmallIntegerField(default=4)
    is_active = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_cycles',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(min_team_size__gte=1),
                name='cycle_min_team_size_gte_1',
            ),
            models.CheckConstraint(
                condition=models.Q(max_team_size__gte=models.F('min_team_size')),
                name='cycle_max_gte_min_team_size',
            ),
            models.CheckConstraint(
                condition=models.Q(registration_end__gt=models.F('registration_start')),
                name='cycle_reg_end_gt_start',
            ),
        ]

    def clean(self):
        if self.min_team_size < 1:
            raise ValidationError({'min_team_size': 'Minimum team size must be at least 1.'})
        if self.max_team_size < self.min_team_size:
            raise ValidationError({'max_team_size': 'Maximum team size cannot be less than minimum team size.'})
        if self.registration_start and self.registration_end and self.registration_end <= self.registration_start:
            raise ValidationError({'registration_end': 'Registration end date must be after start date.'})

    @property
    def is_registration_open(self) -> bool:
        now = timezone.now()
        return self.is_active and self.registration_start <= now <= self.registration_end

    def __str__(self):
        return f'{self.name} ({self.academic_year} - {self.semester})'
