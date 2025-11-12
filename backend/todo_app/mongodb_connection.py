"""
Custom MongoDB connection class for Agentic To-Do Assistant.
This module provides a custom MongoDB connection using PyMongo directly.
"""

import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class MongoDB:
    """Custom MongoDB connection class."""
    
    def __init__(self):
        self._mongo_uri = getattr(settings, 'MONGODB_URI', 'mongodb://localhost:27017')
        self._db_name = getattr(settings, 'MONGODB_DATABASE', 'AgenticTodo')
        self._client = None
        self._db = None
        self._tasks_collection = None
    
    @classmethod
    def get_client(cls, db_name: str):
        """
        Returns a MongoClient and a database object for the given database name.
        """
        mongo_uri = getattr(settings, 'MONGODB_URI', 'mongodb://localhost:27017')
        client = MongoClient(mongo_uri)
        db = client[db_name]
        return client, db

    @classmethod
    def get_tasks_collection(cls):
        """
        Shortcut to directly get the tasks collection from 'AgenticTodo' database.
        """
        db_name = getattr(settings, 'MONGODB_DATABASE', 'AgenticTodo')
        client, db = cls.get_client(db_name)
        return client, db["tasks"]
    
    def connect(self):
        """Establish connection to MongoDB."""
        try:
            self._client = MongoClient(self._mongo_uri, serverSelectionTimeoutMS=5000)
            self._db = self._client[self._db_name]
            self._tasks_collection = self._db["tasks"]
            
            # Test connection
            self._client.admin.command('ping')
            logger.info(f"Successfully connected to MongoDB: {self._db_name}")
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            self._client = None
            self._db = None
            self._tasks_collection = None
    
    def is_connected(self):
        """Check if MongoDB connection is active."""
        try:
            if self._client:
                self._client.admin.command('ping')
                return True
        except:
            pass
        return False
    
    def get_collection(self, collection_name):
        """Get a MongoDB collection."""
        if self._db is not None:
            return self._db[collection_name]
        return None
    
    def close(self):
        """Close MongoDB connection."""
        if self._client:
            self._client.close()
            logger.info("MongoDB connection closed")


# Global MongoDB connection instance
mongodb = None

def get_mongodb():
    """Get MongoDB connection instance."""
    global mongodb
    if mongodb is None:
        mongodb = MongoDB()
        mongodb.connect()
    return mongodb


class TaskManager:
    """Task management using custom MongoDB connection."""
    
    def __init__(self):
        self.collection = None
    
    def get_collection(self):
        """Get tasks collection."""
        if self.collection is None:
            mongodb = get_mongodb()
            self.collection = mongodb.get_collection('tasks')
        return self.collection
    
    def create_task(self, task_data):
        """Create a new task."""
        collection = self.get_collection()
        if collection is not None:
            try:
                result = collection.insert_one(task_data)
                logger.info(f"Task created with ID: {result.inserted_id}")
                return result.inserted_id
            except Exception as e:
                logger.error(f"Error creating task: {e}")
                return None
        return None
    
    def get_task(self, task_id):
        """Get a task by ID."""
        collection = self.get_collection()
        if collection is not None:
            try:
                from bson import ObjectId
                task = collection.find_one({"_id": ObjectId(task_id)})
                return task
            except Exception as e:
                logger.error(f"Error getting task: {e}")
                return None
        return None
    
    def get_all_tasks(self):
        """Get all tasks."""
        collection = self.get_collection()
        if collection is not None:
            try:
                tasks = list(collection.find())
                return tasks
            except Exception as e:
                logger.error(f"Error getting all tasks: {e}")
                return []
        return []
    
    def update_task(self, task_id, update_data):
        """Update a task."""
        collection = self.get_collection()
        if collection is not None:
            try:
                from bson import ObjectId
                result = collection.update_one(
                    {"_id": ObjectId(task_id)},
                    {"$set": update_data}
                )
                return result.modified_count > 0
            except Exception as e:
                logger.error(f"Error updating task: {e}")
                return False
        return False
    
    def delete_task(self, task_id):
        """Delete a task."""
        collection = self.get_collection()
        if collection is not None:
            try:
                from bson import ObjectId
                result = collection.delete_one({"_id": ObjectId(task_id)})
                return result.deleted_count > 0
            except Exception as e:
                logger.error(f"Error deleting task: {e}")
                return False
        return False
    
    def get_tasks_by_status(self, status):
        """Get tasks by status."""
        collection = self.get_collection()
        if collection is not None:
            try:
                tasks = list(collection.find({"status": status}))
                return tasks
            except Exception as e:
                logger.error(f"Error getting tasks by status: {e}")
                return []
        return []
    
    def get_tasks_by_date_range(self, start_date, end_date):
        """Get tasks within a date range."""
        collection = self.get_collection()
        if collection is not None:
            try:
                tasks = list(collection.find({
                    "scheduled_time": {
                        "$gte": start_date,
                        "$lte": end_date
                    }
                }))
                return tasks
            except Exception as e:
                logger.error(f"Error getting tasks by date range: {e}")
                return []
        return []


class ReminderManager:
    """Reminder management using custom MongoDB connection."""
    
    def __init__(self):
        self.collection = None
    
    def get_collection(self):
        """Get reminders collection."""
        if self.collection is None:
            mongodb = get_mongodb()
            self.collection = mongodb.get_collection('reminders')
        return self.collection
    
    def create_reminder(self, reminder_data):
        """Create a new reminder record."""
        collection = self.get_collection()
        if collection is not None:
            try:
                result = collection.insert_one(reminder_data)
                logger.info(f"Reminder created with ID: {result.inserted_id}")
                return result.inserted_id
            except Exception as e:
                logger.error(f"Error creating reminder: {e}")
                return None
        return None
    
    def get_reminders_by_task(self, task_id):
        """Get reminders for a specific task."""
        collection = self.get_collection()
        if collection is not None:
            try:
                reminders = list(collection.find({"task_id": task_id}))
                return reminders
            except Exception as e:
                logger.error(f"Error getting reminders by task: {e}")
                return []
        return []
    
    def get_all_reminders(self):
        """Get all reminders."""
        collection = self.get_collection()
        if collection is not None:
            try:
                reminders = list(collection.find())
                return reminders
            except Exception as e:
                logger.error(f"Error getting all reminders: {e}")
                return []
        return []


class AnalyticsManager:
    """Analytics management using custom MongoDB connection."""
    
    def __init__(self):
        self.collection = None
    
    def get_collection(self):
        """Get analytics collection."""
        if self.collection is None:
            mongodb = get_mongodb()
            self.collection = mongodb.get_collection('analytics')
        return self.collection
    
    def log_event(self, event_data):
        """Log an analytics event."""
        collection = self.get_collection()
        if collection is not None:
            try:
                result = collection.insert_one(event_data)
                logger.info(f"Analytics event logged with ID: {result.inserted_id}")
                return result.inserted_id
            except Exception as e:
                logger.error(f"Error logging analytics event: {e}")
                return None
        return None
    
    def get_completion_stats(self, days=30):
        """Get task completion statistics."""
        collection = self.get_collection()
        if collection is not None:
            try:
                from datetime import datetime, timedelta
                cutoff_date = datetime.now() - timedelta(days=days)
                
                # Count completed tasks
                completed_count = collection.count_documents({
                    'event_type': 'task_completed',
                    'timestamp': {'$gte': cutoff_date}
                })
                
                # Count created tasks
                created_count = collection.count_documents({
                    'event_type': 'task_created',
                    'timestamp': {'$gte': cutoff_date}
                })
                
                # Calculate completion rate
                completion_rate = (completed_count / created_count * 100) if created_count > 0 else 0
                
                return {
                    'completed_tasks': completed_count,
                    'created_tasks': created_count,
                    'completion_rate': round(completion_rate, 2),
                    'period_days': days
                }
            except Exception as e:
                logger.error(f"Error getting completion stats: {e}")
                return {}
        return {}


# Global manager instances
task_manager = TaskManager()
reminder_manager = ReminderManager()
analytics_manager = AnalyticsManager()
