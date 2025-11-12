from django.db import models
from django.utils import timezone
from datetime import datetime, timedelta
import pytz


class Task(models.Model):
    """
    Model to represent a task with scheduling and completion tracking.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('overdue', 'Overdue'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ]
    
    # Basic task information
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    
    # Scheduling
    scheduled_time = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Reminder tracking
    pre_reminder_sent = models.BooleanField(default=False)
    post_reminder_sent = models.BooleanField(default=False)
    completion_checked = models.BooleanField(default=False)
    
    # User interaction
    user_response = models.BooleanField(null=True, blank=True)  # True for completed, False for not completed
    user_response_time = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['scheduled_time']
    
    def __str__(self):
        return f"{self.title} - {self.scheduled_time.strftime('%Y-%m-%d %H:%M')}"
    
    def is_overdue(self):
        """Check if task is overdue (past scheduled time and not completed)."""
        now = timezone.now()
        return now > self.scheduled_time and self.status != 'completed'
    
    def update_status(self):
        """Update task status based on current time and completion."""
        if self.status == 'completed':
            return
        
        if self.is_overdue():
            self.status = 'overdue'
        else:
            self.status = 'pending'
        self.save()
    
    def mark_completed(self, user_response=True):
        """Mark task as completed with user response."""
        self.status = 'completed'
        self.user_response = user_response
        self.user_response_time = timezone.now()
        self.completion_checked = True
        self.save()
    
    def get_pre_reminder_time(self):
        """Get the time when pre-task reminder should be sent."""
        reminder_minutes = 5  # Default 5 minutes before
        return self.scheduled_time - timedelta(minutes=reminder_minutes)
    
    def get_post_reminder_time(self):
        """Get the time when post-task reminder should be sent."""
        reminder_hours = 1  # Default 1 hour after
        return self.scheduled_time + timedelta(hours=reminder_hours)
    
    def should_send_pre_reminder(self):
        """Check if pre-task reminder should be sent."""
        now = timezone.now()
        reminder_time = self.get_pre_reminder_time()
        return (not self.pre_reminder_sent and 
                now >= reminder_time and 
                now < self.scheduled_time and
                self.status == 'pending')
    
    def should_send_post_reminder(self):
        """Check if post-task reminder should be sent."""
        now = timezone.now()
        reminder_time = self.get_post_reminder_time()
        return (not self.post_reminder_sent and 
                not self.completion_checked and
                now >= reminder_time and
                self.status != 'completed')
    
    def mark_pre_reminder_sent(self):
        """Mark pre-task reminder as sent."""
        self.pre_reminder_sent = True
        self.save()
    
    def mark_post_reminder_sent(self):
        """Mark post-task reminder as sent."""
        self.post_reminder_sent = True
        self.save()


class TaskReminder(models.Model):
    """
    Model to track reminder history and interactions.
    """
    REMINDER_TYPES = [
        ('pre_task', 'Pre-Task Reminder'),
        ('post_task', 'Post-Task Reminder'),
        ('evening_summary', 'Evening Summary'),
    ]
    
    task = models.ForeignKey(Task, on_delete=models.CASCADE, null=True, blank=True)
    reminder_type = models.CharField(max_length=20, choices=REMINDER_TYPES)
    sent_at = models.DateTimeField(auto_now_add=True)
    message = models.TextField()
    user_response = models.BooleanField(null=True, blank=True)
    response_time = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-sent_at']
    
    def __str__(self):
        return f"{self.reminder_type} - {self.sent_at.strftime('%Y-%m-%d %H:%M')}"
