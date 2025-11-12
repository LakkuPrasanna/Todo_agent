"""
MongoDB integration utilities for the Todo Assistant.
This module provides functions to interact with MongoDB for storing
task data, user preferences, and analytics.
"""

import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class MongoDBConnection:
    """MongoDB connection manager."""
    
    def __init__(self):
        self.client = None
        self.db = None
        self.connect()
    
    def connect(self):
        """Establish connection to MongoDB."""
        try:
            mongodb_uri = getattr(settings, 'MONGODB_URI', 'mongodb://localhost:27017/todo_assistant')
            database_name = getattr(settings, 'MONGODB_DATABASE', 'todo_assistant')
            
            self.client = MongoClient(mongodb_uri, serverSelectionTimeoutMS=5000)
            self.db = self.client[database_name]
            
            # Test connection
            self.client.admin.command('ping')
            logger.info(f"Successfully connected to MongoDB: {database_name}")
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            self.client = None
            self.db = None
    
    def is_connected(self):
        """Check if MongoDB connection is active."""
        try:
            if self.client:
                self.client.admin.command('ping')
                return True
        except:
            pass
        return False
    
    def get_collection(self, collection_name):
        """Get a MongoDB collection."""
        if self.db:
            return self.db[collection_name]
        return None


# Global MongoDB connection instance
mongodb = MongoDBConnection()


class TaskAnalytics:
    """Class for storing and retrieving task analytics in MongoDB."""
    
    def __init__(self):
        self.collection = mongodb.get_collection('task_analytics')
    
    def log_task_creation(self, task_data):
        """Log task creation event."""
        if self.collection:
            try:
                analytics_data = {
                    'event_type': 'task_created',
                    'timestamp': task_data.get('created_at'),
                    'task_title': task_data.get('title'),
                    'priority': task_data.get('priority'),
                    'scheduled_time': task_data.get('scheduled_time'),
                }
                self.collection.insert_one(analytics_data)
            except Exception as e:
                logger.error(f"Error logging task creation: {e}")
    
    def log_task_completion(self, task_data, completion_time):
        """Log task completion event."""
        if self.collection:
            try:
                analytics_data = {
                    'event_type': 'task_completed',
                    'timestamp': completion_time,
                    'task_title': task_data.get('title'),
                    'priority': task_data.get('priority'),
                    'scheduled_time': task_data.get('scheduled_time'),
                    'completion_delay': self._calculate_completion_delay(
                        task_data.get('scheduled_time'), completion_time
                    )
                }
                self.collection.insert_one(analytics_data)
            except Exception as e:
                logger.error(f"Error logging task completion: {e}")
    
    def log_reminder_sent(self, reminder_type, task_data, sent_time):
        """Log reminder sent event."""
        if self.collection:
            try:
                analytics_data = {
                    'event_type': 'reminder_sent',
                    'reminder_type': reminder_type,
                    'timestamp': sent_time,
                    'task_title': task_data.get('title'),
                    'priority': task_data.get('priority'),
                }
                self.collection.insert_one(analytics_data)
            except Exception as e:
                logger.error(f"Error logging reminder sent: {e}")
    
    def _calculate_completion_delay(self, scheduled_time, completion_time):
        """Calculate delay in minutes between scheduled and completion time."""
        try:
            from datetime import datetime
            if isinstance(scheduled_time, str):
                scheduled_time = datetime.fromisoformat(scheduled_time.replace('Z', '+00:00'))
            if isinstance(completion_time, str):
                completion_time = datetime.fromisoformat(completion_time.replace('Z', '+00:00'))
            
            delay = completion_time - scheduled_time
            return delay.total_seconds() / 60  # Convert to minutes
        except Exception as e:
            logger.error(f"Error calculating completion delay: {e}")
            return None
    
    def get_completion_stats(self, days=30):
        """Get task completion statistics for the last N days."""
        if not self.collection:
            return {}
        
        try:
            from datetime import datetime, timedelta
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # Count completed tasks
            completed_count = self.collection.count_documents({
                'event_type': 'task_completed',
                'timestamp': {'$gte': cutoff_date}
            })
            
            # Count created tasks
            created_count = self.collection.count_documents({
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


class UserPreferences:
    """Class for managing user preferences in MongoDB."""
    
    def __init__(self):
        self.collection = mongodb.get_collection('user_preferences')
    
    def set_preference(self, key, value):
        """Set a user preference."""
        if self.collection:
            try:
                self.collection.update_one(
                    {'key': key},
                    {'$set': {'key': key, 'value': value, 'updated_at': datetime.now()}},
                    upsert=True
                )
            except Exception as e:
                logger.error(f"Error setting preference {key}: {e}")
    
    def get_preference(self, key, default=None):
        """Get a user preference."""
        if self.collection:
            try:
                result = self.collection.find_one({'key': key})
                return result['value'] if result else default
            except Exception as e:
                logger.error(f"Error getting preference {key}: {e}")
        return default
    
    def get_all_preferences(self):
        """Get all user preferences."""
        if self.collection:
            try:
                preferences = {}
                for doc in self.collection.find():
                    preferences[doc['key']] = doc['value']
                return preferences
            except Exception as e:
                logger.error(f"Error getting all preferences: {e}")
        return {}


# Global instances
task_analytics = TaskAnalytics()
user_preferences = UserPreferences()
