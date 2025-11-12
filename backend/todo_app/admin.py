from django.contrib import admin
from .models import Task, TaskReminder


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'scheduled_time', 'status', 'priority', 'pre_reminder_sent', 'post_reminder_sent']
    list_filter = ['status', 'priority', 'created_at', 'scheduled_time']
    search_fields = ['title', 'description']
    readonly_fields = ['created_at', 'updated_at', 'user_response_time']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'description', 'priority', 'status')
        }),
        ('Scheduling', {
            'fields': ('scheduled_time',)
        }),
        ('Reminder Status', {
            'fields': ('pre_reminder_sent', 'post_reminder_sent', 'completion_checked')
        }),
        ('User Interaction', {
            'fields': ('user_response', 'user_response_time')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(TaskReminder)
class TaskReminderAdmin(admin.ModelAdmin):
    list_display = ['reminder_type', 'task', 'sent_at', 'user_response']
    list_filter = ['reminder_type', 'sent_at', 'user_response']
    search_fields = ['message', 'task__title']
    readonly_fields = ['sent_at', 'response_time']
