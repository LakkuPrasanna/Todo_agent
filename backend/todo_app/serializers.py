from rest_framework import serializers
from .models import Task, TaskReminder


class TaskSerializer(serializers.ModelSerializer):
    """Serializer for Task model."""
    
    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description', 'priority', 'status',
            'scheduled_time', 'created_at', 'updated_at',
            'pre_reminder_sent', 'post_reminder_sent', 'completion_checked',
            'user_response', 'user_response_time'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_scheduled_time(self, value):
        """Validate that scheduled time is in the future."""
        from django.utils import timezone
        if value <= timezone.now():
            raise serializers.ValidationError("Scheduled time must be in the future.")
        return value


class TaskReminderSerializer(serializers.ModelSerializer):
    """Serializer for TaskReminder model."""
    
    class Meta:
        model = TaskReminder
        fields = [
            'id', 'task', 'reminder_type', 'sent_at', 'message',
            'user_response', 'response_time'
        ]
        read_only_fields = ['id', 'sent_at', 'response_time']


class TaskCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating tasks from natural language input."""
    
    class Meta:
        model = Task
        fields = ['title', 'description', 'priority', 'scheduled_time']
    
    def validate_scheduled_time(self, value):
        """Validate that scheduled time is in the future."""
        from django.utils import timezone
        if value <= timezone.now():
            raise serializers.ValidationError("Scheduled time must be in the future.")
        return value


class TaskUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating task completion status."""
    
    class Meta:
        model = Task
        fields = ['status', 'user_response']
    
    def validate_status(self, value):
        """Validate status transitions."""
        if value not in ['pending', 'completed', 'overdue']:
            raise serializers.ValidationError("Invalid status.")
        return value
