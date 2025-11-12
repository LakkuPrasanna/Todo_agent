import logging
from datetime import datetime
from typing import Dict, Any
from bson import ObjectId

# Configure logging for interactive reminder agent
logger = logging.getLogger('interactive_reminder_agent')
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s - INTERACTIVE_REMINDER - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)


class InteractiveReminderAgent:
    def __init__(self, mongo_client, db_name: str):
        self.db = mongo_client[db_name]
        self.tasks = self.db["tasks"]
        self.user_responses = self.db["user_responses"]

    def create_interactive_reminder(self, task_id: str, task_title: str) -> Dict[str, Any]:
        """Create an interactive reminder with Yes/No options"""
        logger.info(f"🎯 Creating interactive reminder for task: '{task_title}' (ID: {task_id})")
        
        # Store the interactive reminder request
        reminder_data = {
            "task_id": task_id,
            "task_title": task_title,
            "created_at": datetime.utcnow().isoformat(),
            "status": "pending_response",
            "response": None
        }
        
        result = self.user_responses.insert_one(reminder_data)
        reminder_id = str(result.inserted_id)
        
        logger.info(f"✅ Interactive reminder created with ID: {reminder_id}")
        return {
            "reminder_id": reminder_id,
            "task_id": task_id,
            "task_title": task_title,
            "status": "pending_response"
        }

    def process_user_response(self, reminder_id: str, response: str) -> Dict[str, Any]:
        """Process user response (yes/no) to interactive reminder"""
        logger.info(f"📝 Processing user response: '{response}' for reminder ID: {reminder_id}")
        
        if response.lower() not in ['yes', 'no']:
            logger.error(f"❌ Invalid response: '{response}'. Must be 'yes' or 'no'")
            return {"error": "Invalid response. Must be 'yes' or 'no'"}
        
        # Update the reminder response
        self.user_responses.update_one(
            {"_id": ObjectId(reminder_id)},
            {
                "$set": {
                    "response": response.lower(),
                    "responded_at": datetime.utcnow().isoformat(),
                    "status": "completed"
                }
            }
        )
        
        # Get the reminder data
        reminder = self.user_responses.find_one({"_id": ObjectId(reminder_id)})
        task_id = reminder.get("task_id")
        
        if response.lower() == 'yes':
            # Mark task as completed
            self.tasks.update_one(
                {"_id": ObjectId(task_id)},
                {"$set": {"status": "completed", "completed_at": datetime.utcnow().isoformat()}}
            )
            logger.info(f"✅ Task '{task_id}' marked as completed")
            return {
                "status": "success",
                "action": "task_completed",
                "message": "Task marked as completed!"
            }
        else:
            # Keep task as pending
            self.tasks.update_one(
                {"_id": ObjectId(task_id)},
                {"$set": {"status": "pending", "last_reminder_response": "no"}}
            )
            logger.info(f"ℹ️  Task '{task_id}' kept as pending")
            return {
                "status": "success",
                "action": "task_kept_pending",
                "message": "Task kept as pending. You'll get another reminder later."
            }

    def get_pending_reminders(self) -> list:
        """Get all pending interactive reminders"""
        reminders = []
        for reminder in self.user_responses.find({"status": "pending_response"}):
            reminder["_id"] = str(reminder["_id"])
            reminders.append(reminder)
        return reminders

    def get_reminder_by_id(self, reminder_id: str) -> Dict[str, Any]:
        """Get a specific reminder by ID"""
        reminder = self.user_responses.find_one({"_id": ObjectId(reminder_id)})
        if reminder:
            reminder["_id"] = str(reminder["_id"])
        return reminder or {}

    def cleanup_old_reminders(self, days_old: int = 7):
        """Clean up old completed reminders"""
        cutoff_date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        cutoff_date = cutoff_date.replace(day=cutoff_date.day - days_old)
        
        result = self.user_responses.delete_many({
            "status": "completed",
            "responded_at": {"$lt": cutoff_date.isoformat()}
        })
        
        logger.info(f"🧹 Cleaned up {result.deleted_count} old reminders")
        return result.deleted_count

