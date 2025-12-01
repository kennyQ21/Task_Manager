from rest_framework import serializers
from .models import Task, UserPreference
from datetime import date


class TaskSerializer(serializers.ModelSerializer):
    """
    Serializer for Task model with validation.
    """
    class Meta:
        model = Task
        fields = ['id', 'title', 'due_date', 'estimated_hours', 'importance', 'dependencies', 'created_at']
        read_only_fields = ['id', 'created_at']
    
    def validate_importance(self, value):
        """Validate importance is between 1-10."""
        if value < 1 or value > 10:
            raise serializers.ValidationError("Importance must be between 1 and 10")
        return value
    
    def validate_estimated_hours(self, value):
        """Validate estimated_hours is non-negative if provided."""
        if value is not None and value < 0:
            raise serializers.ValidationError("Estimated hours cannot be negative")
        return value
    
    def validate_dependencies(self, value):
        """Validate dependencies is a list."""
        if not isinstance(value, list):
            raise serializers.ValidationError("Dependencies must be a list")
        return value


class TaskInputSerializer(serializers.Serializer):
    """
    Serializer for accepting task input without requiring a database instance.
    Used for the analyze endpoint where tasks may not be persisted.
    """
    id = serializers.IntegerField(required=False, allow_null=True)
    title = serializers.CharField(max_length=255)
    due_date = serializers.DateField(required=False, allow_null=True)
    estimated_hours = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    importance = serializers.IntegerField(min_value=1, max_value=10)
    dependencies = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list
    )
    
    def validate_due_date(self, value):
        """Allow past dates for overdue task handling."""
        return value


class TaskScoreSerializer(serializers.Serializer):
    """
    Serializer for task with calculated priority score and explanation.
    """
    id = serializers.IntegerField(required=False, allow_null=True)
    title = serializers.CharField()
    due_date = serializers.DateField(required=False, allow_null=True)
    estimated_hours = serializers.IntegerField(required=False, allow_null=True)
    importance = serializers.IntegerField()
    dependencies = serializers.ListField(child=serializers.IntegerField(), default=list)
    score = serializers.FloatField()
    explanation = serializers.CharField()
    in_cycle = serializers.BooleanField(default=False)
    priority_level = serializers.CharField()  # HIGH, MEDIUM, LOW


class FeedbackSerializer(serializers.ModelSerializer):
    """
    Serializer for user feedback on task suggestions.
    """
    class Meta:
        model = UserPreference
        fields = ['id', 'task_id', 'was_helpful', 'timestamp', 'strategy_used', 'learned_weights']
        read_only_fields = ['id', 'timestamp', 'learned_weights']
    
    def validate_task_id(self, value):
        """Validate task_id is positive."""
        if value < 0:
            raise serializers.ValidationError("Task ID must be positive")
        return value
