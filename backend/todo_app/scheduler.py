"""
APScheduler implementation for task reminders and evening summaries.
This module handles scheduling and sending reminders for tasks.
"""

import os
import logging
from datetime import datetime, timedelta
from django.utils import timezone
from django.conf import settings
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
import django
from django.apps import apps

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'todo_project.settings')
django.setup()

logger = logging.getLogger(__name__)


class TaskScheduler:
    """Main scheduler class for managing task reminders and summaries."""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.setup_scheduler()
        self.setup_jobs()
    
    def setup_scheduler(self):
        """Setup the scheduler with event listeners."""
        self.scheduler.add_listener(self.job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(self.job_error, EVENT_JOB_ERROR)
        logger.info("Scheduler setup completed")
    
    def setup_jobs(self):
        """Setup recurring jobs for task monitoring."""
        # Check for reminders every minute
        self.scheduler.add_job(
            func=self.check_pre_task_reminders,
            trigger=IntervalTrigger(minutes=1),
            id='check_pre_task_reminders',
            name='Check Pre-Task Reminders',
            replace_existing=True
        )
        
        # Check for post-task reminders every 5 minutes
        self.scheduler.add_job(
            func=self.check_post_task_reminders,
            trigger=IntervalTrigger(minutes=5),
            id='check_post_task_reminders',
            name='Check Post-Task Reminders',
            replace_existing=True
        )
        
        # Send evening summary at configured hour
        evening_hour = getattr(settings, 'EVENING_SUMMARY_HOUR', 20)
        self.scheduler.add_job(
            func=self.send_evening_summary,
            trigger=CronTrigger(hour=evening_hour, minute=0),
            id='evening_summary',
            name='Evening Summary',
            replace_existing=True
        )
        
        # Update task statuses every hour
        self.scheduler.add_job(
            func=self.update_task_statuses,
            trigger=IntervalTrigger(hours=1),
            id='update_task_statuses',
            name='Update Task Statuses',
            replace_existing=True
        )
        
        logger.info("All scheduler jobs added")
    
    def start(self):
        """Start the scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Task scheduler started")
    
    def stop(self):
        """Stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Task scheduler stopped")
    
    def check_pre_task_reminders(self):
        """Check and send pre-task reminders."""
        try:
            from .mongodb_connection import task_manager, reminder_manager
            
            # Get all tasks
            all_tasks = task_manager.get_all_tasks()
            now = datetime.now()
            
            for task in all_tasks:
                # Check if task needs pre-task reminder
                if (not task.get('pre_reminder_sent', False) and 
                    task.get('status') == 'pending' and
                    datetime.fromisoformat(task['scheduled_time']) > now):
                    
                    # Check if it's time for pre-task reminder (5 minutes before)
                    scheduled_time = datetime.fromisoformat(task['scheduled_time'])
                    reminder_time = scheduled_time - timedelta(minutes=5)
                    
                    if now >= reminder_time:
                        self.send_pre_task_reminder(task)
                        
                        # Update task
                        task_manager.update_task(task['_id'], {
                            'pre_reminder_sent': True,
                            'updated_at': datetime.now().isoformat()
                        })
                        
                        # Log reminder
                        reminder_manager.create_reminder({
                            'task_id': str(task['_id']),
                            'reminder_type': 'pre_task',
                            'message': f"Pre-task reminder sent for: {task['title']}",
                            'sent_at': datetime.now().isoformat()
                        })
                        
                        logger.info(f"Pre-task reminder sent for task: {task['title']}")
                    
        except Exception as e:
            logger.error(f"Error checking pre-task reminders: {e}")
    
    def check_post_task_reminders(self):
        """Check and send post-task reminders."""
        try:
            from .mongodb_connection import task_manager, reminder_manager
            
            # Get all tasks
            all_tasks = task_manager.get_all_tasks()
            now = datetime.now()
            
            for task in all_tasks:
                # Check if task needs post-task reminder
                if (not task.get('post_reminder_sent', False) and 
                    not task.get('completion_checked', False) and
                    datetime.fromisoformat(task['scheduled_time']) < now):
                    
                    # Check if it's time for post-task reminder (1 hour after)
                    scheduled_time = datetime.fromisoformat(task['scheduled_time'])
                    reminder_time = scheduled_time + timedelta(hours=1)
                    
                    if now >= reminder_time:
                        self.send_post_task_reminder(task)
                        
                        # Update task
                        task_manager.update_task(task['_id'], {
                            'post_reminder_sent': True,
                            'updated_at': datetime.now().isoformat()
                        })
                        
                        # Log reminder
                        reminder_manager.create_reminder({
                            'task_id': str(task['_id']),
                            'reminder_type': 'post_task',
                            'message': f"Post-task reminder sent for: {task['title']}",
                            'sent_at': datetime.now().isoformat()
                        })
                        
                        logger.info(f"Post-task reminder sent for task: {task['title']}")
                    
        except Exception as e:
            logger.error(f"Error checking post-task reminders: {e}")
    
    def send_evening_summary(self):
        """Send evening summary of all tasks."""
        try:
            from .mongodb_connection import task_manager, reminder_manager
            
            # Get all tasks
            all_tasks = task_manager.get_all_tasks()
            today = datetime.now().date()
            
            # Filter today's tasks
            today_tasks = []
            for task in all_tasks:
                task_date = datetime.fromisoformat(task['scheduled_time']).date()
                if task_date == today:
                    today_tasks.append(task)
            
            completed_tasks = [t for t in today_tasks if t.get('status') == 'completed']
            pending_tasks = [t for t in today_tasks if t.get('status') == 'pending']
            overdue_tasks = [t for t in today_tasks if t.get('status') == 'overdue']
            
            # Create summary message
            summary_message = self.create_evening_summary_message(
                completed_tasks, pending_tasks, overdue_tasks
            )
            
            # Log summary
            reminder_manager.create_reminder({
                'reminder_type': 'evening_summary',
                'message': summary_message,
                'sent_at': datetime.now().isoformat()
            })
            
            logger.info("Evening summary sent")
            
        except Exception as e:
            logger.error(f"Error sending evening summary: {e}")
    
    def update_task_statuses(self):
        """Update task statuses based on current time."""
        try:
            from .mongodb_connection import task_manager
            
            # Get all tasks
            all_tasks = task_manager.get_all_tasks()
            now = datetime.now()
            
            for task in all_tasks:
                if task.get('status') != 'completed':
                    scheduled_time = datetime.fromisoformat(task['scheduled_time'])
                    
                    # Update status based on current time
                    if now > scheduled_time:
                        new_status = 'overdue'
                    else:
                        new_status = 'pending'
                    
                    if task.get('status') != new_status:
                        task_manager.update_task(task['_id'], {
                            'status': new_status,
                            'updated_at': datetime.now().isoformat()
                        })
                
            logger.info("Task statuses updated")
            
        except Exception as e:
            logger.error(f"Error updating task statuses: {e}")
    
    def send_pre_task_reminder(self, task):
        """Send pre-task reminder for a specific task."""
        # This would integrate with your notification system
        # For now, we'll just log it
        scheduled_time = datetime.fromisoformat(task['scheduled_time'])
        message = f"🔔 Reminder: '{task['title']}' is scheduled in 5 minutes at {scheduled_time.strftime('%H:%M')}"
        logger.info(f"PRE-TASK REMINDER: {message}")
        
        # Here you could integrate with:
        # - Email notifications
        # - Push notifications
        # - SMS
        # - Desktop notifications
        # - WebSocket to frontend
    
    def send_post_task_reminder(self, task):
        """Send post-task reminder for a specific task."""
        # This would integrate with your notification system
        message = f"❓ Task Check: Did you complete '{task['title']}'? Please respond Yes or No."
        logger.info(f"POST-TASK REMINDER: {message}")
        
        # Here you could integrate with:
        # - Email notifications with Yes/No links
        # - Push notifications
        # - SMS
        # - Desktop notifications
        # - WebSocket to frontend
    
    def create_evening_summary_message(self, completed_tasks, pending_tasks, overdue_tasks):
        """Create evening summary message."""
        message = "📊 Evening Summary - Today's Tasks:\n\n"
        
        if completed_tasks:
            message += f"✅ Completed Tasks ({len(completed_tasks)}):\n"
            for task in completed_tasks:
                message += f"  • {task['title']}\n"
            message += "\n"
        
        if pending_tasks:
            message += f"⏳ Pending Tasks ({len(pending_tasks)}):\n"
            for task in pending_tasks:
                scheduled_time = datetime.fromisoformat(task['scheduled_time'])
                message += f"  • {task['title']} (due: {scheduled_time.strftime('%H:%M')})\n"
            message += "\n"
        
        if overdue_tasks:
            message += f"⚠️ Overdue Tasks ({len(overdue_tasks)}):\n"
            for task in overdue_tasks:
                scheduled_time = datetime.fromisoformat(task['scheduled_time'])
                message += f"  • {task['title']} (was due: {scheduled_time.strftime('%H:%M')})\n"
            message += "\n"
        
        if not any([completed_tasks, pending_tasks, overdue_tasks]):
            message += "No tasks scheduled for today. Great job! 🎉"
        
        return message
    
    def schedule_task_reminder(self, task):
        """Schedule specific reminders for a task."""
        try:
            # Schedule pre-task reminder
            pre_reminder_time = task.get_pre_reminder_time()
            if pre_reminder_time > timezone.now():
                self.scheduler.add_job(
                    func=self.send_pre_task_reminder,
                    trigger=DateTrigger(run_date=pre_reminder_time),
                    args=[task],
                    id=f'pre_reminder_{task.id}',
                    name=f'Pre-reminder for {task.title}',
                    replace_existing=True
                )
            
            # Schedule post-task reminder
            post_reminder_time = task.get_post_reminder_time()
            self.scheduler.add_job(
                func=self.send_post_task_reminder,
                trigger=DateTrigger(run_date=post_reminder_time),
                args=[task],
                id=f'post_reminder_{task.id}',
                name=f'Post-reminder for {task.title}',
                replace_existing=True
            )
            
            logger.info(f"Scheduled reminders for task: {task.title}")
            
        except Exception as e:
            logger.error(f"Error scheduling reminders for task {task.id}: {e}")
    
    def cancel_task_reminders(self, task):
        """Cancel scheduled reminders for a task."""
        try:
            self.scheduler.remove_job(f'pre_reminder_{task.id}')
            self.scheduler.remove_job(f'post_reminder_{task.id}')
            logger.info(f"Cancelled reminders for task: {task.title}")
        except Exception as e:
            logger.error(f"Error cancelling reminders for task {task.id}: {e}")
    
    def job_executed(self, event):
        """Handle successful job execution."""
        logger.info(f"Job {event.job_id} executed successfully")
    
    def job_error(self, event):
        """Handle job execution errors."""
        logger.error(f"Job {event.job_id} failed with exception: {event.exception}")


# Global scheduler instance
task_scheduler = TaskScheduler()


def start_scheduler():
    """Start the task scheduler."""
    task_scheduler.start()


def stop_scheduler():
    """Stop the task scheduler."""
    task_scheduler.stop()


if __name__ == "__main__":
    # For testing purposes
    start_scheduler()
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_scheduler()
