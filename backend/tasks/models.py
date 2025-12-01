from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class Task(models.Model):
    """
    Task model representing a task with priority scoring attributes.
    """
    title = models.CharField(max_length=255)
    due_date = models.DateField(null=True, blank=True)
    estimated_hours = models.IntegerField(
        null=True, 
        blank=True,
        validators=[MinValueValidator(0)]
    )
    importance = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text="Importance rating from 1-10"
    )
    dependencies = models.JSONField(
        default=list,
        blank=True,
        help_text="List of task IDs that this task depends on"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title


class UserPreference(models.Model):
    """
    Model to store user feedback and learned preferences for task prioritization.
    """
    task_id = models.IntegerField(help_text="The task ID that received feedback")
    was_helpful = models.BooleanField(help_text="Whether the task suggestion was helpful")
    timestamp = models.DateTimeField(default=timezone.now, help_text="When the feedback was given")
    strategy_used = models.CharField(
        max_length=50, 
        default='smart_balance',
        help_text="Which strategy was used"
    )
    learned_weights = models.JSONField(
        default=dict,
        blank=True,
        null=True,
        help_text="Learned weight adjustments for strategies"
    )
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"Feedback for task {self.task_id} - {'Helpful' if self.was_helpful else 'Not Helpful'}"
