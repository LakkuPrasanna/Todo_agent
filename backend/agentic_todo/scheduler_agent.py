from datetime import datetime, timedelta
from typing import Dict, Any
import threading
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.date import DateTrigger
from plyer import notification
from bson import ObjectId

# Configure logging for scheduler agent
logger = logging.getLogger('scheduler_agent')
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - SCHEDULER - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)


class SchedulerAgent:
    _scheduler = None
    _lock = threading.Lock()

    def __init__(self, mongo_client, db_name: str):
        self.db = mongo_client[db_name]
        self.tasks = self.db["tasks"]
        self._ensure_scheduler()

    def _ensure_scheduler(self):
        with SchedulerAgent._lock:
            if SchedulerAgent._scheduler is None:
                SchedulerAgent._scheduler = BackgroundScheduler()
                SchedulerAgent._scheduler.start()
                # Schedule daily summary generation at 9 PM
                self._schedule_daily_summary()

    def ensure_job_for_task(self, task: Dict[str, Any]):
        task_id = task.get("_id") or str(task.get("_id"))
        scheduled_for = datetime.fromisoformat(task["scheduled_for"]) if isinstance(task["scheduled_for"], str) else task["scheduled_for"]
        adv_time = scheduled_for - timedelta(minutes=15)
        due_time = scheduled_for
        post_time = scheduled_for + timedelta(minutes=15)

        # Check if jobs already exist for this task to prevent duplicates
        # Look for any job that contains this task_id (regardless of timestamp)
        existing_jobs = [job.id for job in SchedulerAgent._scheduler.get_jobs() if task_id in job.id]
        if existing_jobs:
            logger.info(f"⚠️  Jobs already exist for task '{task.get('title', 'Untitled')}' (ID: {task_id}): {existing_jobs}")
            logger.info(f"⚠️  Skipping duplicate scheduling to prevent multiple notifications")
            return

        logger.info(f"📅 Scheduling reminders for task '{task.get('title', 'Untitled')}' (ID: {task_id})")
        logger.info(f"   Task scheduled for: {scheduled_for}")
        logger.info(f"   Advanced reminder: {adv_time}")
        logger.info(f"   Due reminder: {due_time}")
        logger.info(f"   Post reminder: {post_time}")

        self._schedule_notification(task_id, task, adv_time, "Advanced Reminder: " + task.get("title", "Task"))
        self._schedule_notification(task_id, task, due_time, "Due Now: " + task.get("title", "Task"))
        self._schedule_post(task_id, task, post_time)

    def _schedule_notification(self, task_id: str, task: Dict[str, Any], run_time: datetime, title: str):
        now = datetime.now()
        original_run_time = run_time
        
        # Only reschedule if the time is significantly in the past (more than 1 minute)
        if run_time < now - timedelta(minutes=1):
            # If the time is significantly in the past, schedule it immediately but with a small delay
            # to ensure proper ordering of notifications
            if "Advanced Reminder" in title:
                run_time = now + timedelta(seconds=2)  # Advanced reminder first
            elif "Due Now" in title:
                run_time = now + timedelta(seconds=5)   # Due notification second
            else:
                run_time = now + timedelta(seconds=8)   # Other notifications last
            logger.warning(f"⚠️  Notification time significantly in past ({original_run_time}), rescheduling to: {run_time}")
        elif run_time < now:
            # If it's only slightly in the past (less than 1 minute), keep the original time
            # This handles cases where the task was scheduled for "now" but processing took a few seconds
            logger.info(f"ℹ️  Notification time slightly in past ({original_run_time}), keeping original time: {run_time}")

        # Use a more stable job ID that doesn't change with slight time differences
        job_id = f"notif-{task_id}-{title.replace(' ', '_').replace(':', '')}"
        logger.info(f"🔔 Scheduling notification '{title}' at {run_time} (Job ID: {job_id})")
        
        SchedulerAgent._scheduler.add_job(
            self._show_notification,
            trigger=DateTrigger(run_date=run_time),
            args=[title, task.get("description", "")],
            id=job_id,
            replace_existing=True,
            misfire_grace_time=60,
        )

    def _show_notification(self, title: str, message: str):
        try:
            # Truncate to avoid Windows notification length limits
            original_title = title
            original_message = message
            title = title[:60] if len(title) > 60 else title
            message = (message or '')[:60] if len(message or '') > 60 else (message or '')
            
            logger.info(f"🔔 SENDING NOTIFICATION: '{title}' - '{message}'")
            notification.notify(title=title, message=message, timeout=5)
            logger.info(f"✅ Notification sent successfully")
        except Exception as e:
            logger.error(f"❌ Failed to send notification: {str(e)}")
            logger.error(f"   Original title: '{original_title}'")
            logger.error(f"   Original message: '{original_message}'")

    def _schedule_post(self, task_id: str, task: Dict[str, Any], run_time: datetime):
        now = datetime.now()
        if run_time < now:
            # If post reminder time is in the past, schedule it for 15 minutes after now
            # to maintain the proper 15-minute delay after the due time
            run_time = now + timedelta(minutes=15)
            logger.warning(f"⚠️  Post reminder time in past, rescheduling to: {run_time}")
        
        # Use a stable job ID for post reminders
        job_id = f"post-{task_id}"
        logger.info(f"📝 Scheduling post reminder for task '{task.get('title', 'Untitled')}' at {run_time} (Job ID: {job_id})")
        
        SchedulerAgent._scheduler.add_job(
            self._post_reminder,
            trigger=DateTrigger(run_date=run_time),
            args=[task_id],
            id=job_id,
            replace_existing=True,
            misfire_grace_time=60,
        )

    def _post_reminder(self, task_id: str):
        logger.info(f"📝 EXECUTING POST REMINDER for task ID: {task_id}")
        doc = self.tasks.find_one({"_id": ObjectId(task_id)})
        title = (doc or {}).get("title", "Task")
        
        # Truncate title to avoid length issues
        title = title[:40] if len(title) > 40 else title
        message = "Have you completed this task? Reply with 'yes' or 'no'"
        
        try:
            logger.info(f"🔔 SENDING INTERACTIVE POST REMINDER: 'Post: {title}' - '{message}'")
            notification.notify(title=f"Post: {title}", message=message, timeout=10)
            logger.info(f"✅ Interactive post reminder sent successfully")
            
            # Create interactive reminder record
            from .interactive_reminder_agent import InteractiveReminderAgent
            interactive_agent = InteractiveReminderAgent(self.db.client, self.db.name)
            reminder = interactive_agent.create_interactive_reminder(task_id, title)
            logger.info(f"📋 Interactive reminder created: {reminder}")
            
        except Exception as e:
            logger.error(f"❌ Failed to send interactive post reminder: {str(e)}")

    def _schedule_daily_summary(self):
        """Schedule daily summary generation at 9 PM"""
        from apscheduler.triggers.cron import CronTrigger
        
        logger.info("📊 Scheduling daily summary generation at 9:00 PM")
        SchedulerAgent._scheduler.add_job(
            self._generate_daily_summary,
            trigger=CronTrigger(hour=21, minute=0),  # 9:00 PM daily
            id="daily_summary",
            replace_existing=True,
            misfire_grace_time=300,  # 5 minutes grace period
        )

    def _generate_daily_summary(self):
        """Generate and save daily summary"""
        logger.info("📊 DAILY SUMMARY: Generating scheduled summary")
        try:
            from .summarizer_agent import SummarizerAgent
            summarizer = SummarizerAgent(self.db.client, self.db.name)
            summary = summarizer.generate_summary()
            logger.info(f"✅ DAILY SUMMARY: Generated successfully - {summary.get('total', 0)} total tasks")
        except Exception as e:
            logger.error(f"❌ DAILY SUMMARY: Failed to generate - {str(e)}")


