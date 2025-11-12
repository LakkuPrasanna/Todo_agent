from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from django.db.models import Q
from .models import Task, TaskReminder
from .serializers import TaskSerializer, TaskReminderSerializer, TaskCreateSerializer, TaskUpdateSerializer
from .groq_parser import task_parser
from .mongodb_connection import task_manager, reminder_manager, analytics_manager
from datetime import datetime
import json


class TaskViewSet(viewsets.ViewSet):
    """ViewSet for managing tasks using MongoDB."""
    
    def list(self, request):
        """Get all tasks."""
        try:
            tasks = task_manager.get_all_tasks()
            # Convert ObjectId to string for JSON serialization
            for task in tasks:
                task['id'] = str(task['_id'])
                del task['_id']
            return Response(tasks)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def create(self, request):
        """Create a new task."""
        try:
            task_data = request.data.copy()
            
            # Set all required fields with defaults
            task_data['created_at'] = datetime.now().isoformat()
            task_data['updated_at'] = datetime.now().isoformat()
            task_data['status'] = task_data.get('status', 'pending')
            task_data['priority'] = task_data.get('priority', 'medium')
            task_data['description'] = task_data.get('description', '')
            task_data['pre_reminder_sent'] = False
            task_data['post_reminder_sent'] = False
            task_data['completion_checked'] = False
            task_data['user_response'] = None
            task_data['user_response_time'] = None
            
            task_id = task_manager.create_task(task_data)
            if task_id:
                # Log analytics
                analytics_manager.log_event({
                    'event_type': 'task_created',
                    'timestamp': datetime.now(),
                    'task_id': str(task_id),
                    'task_title': task_data.get('title'),
                    'priority': task_data.get('priority'),
                    'scheduled_time': task_data.get('scheduled_time')
                })
                
                # Convert ObjectId to string and remove _id field
                task_data['id'] = str(task_id)
                if '_id' in task_data:
                    del task_data['_id']
                return Response(task_data, status=status.HTTP_201_CREATED)
            else:
                return Response({'error': 'Failed to create task'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def retrieve(self, request, pk=None):
        """Get a specific task."""
        try:
            task = task_manager.get_task(pk)
            if task:
                # Convert ObjectId to string and remove _id field
                task['id'] = str(task['_id'])
                del task['_id']
                return Response(task)
            else:
                return Response({'error': 'Task not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def update(self, request, pk=None):
        """Update a task."""
        try:
            update_data = request.data.copy()
            update_data['updated_at'] = datetime.now().isoformat()
            
            success = task_manager.update_task(pk, update_data)
            if success:
                task = task_manager.get_task(pk)
                if task:
                    # Convert ObjectId to string and remove _id field
                    task['id'] = str(task['_id'])
                    del task['_id']
                    return Response(task)
                else:
                    return Response({'error': 'Task not found'}, status=status.HTTP_404_NOT_FOUND)
            else:
                return Response({'error': 'Failed to update task'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def destroy(self, request, pk=None):
        """Delete a task."""
        try:
            success = task_manager.delete_task(pk)
            if success:
                return Response({'message': 'Task deleted successfully'})
            else:
                return Response({'error': 'Task not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['post'])
    def mark_completed(self, request, pk=None):
        """Mark a task as completed."""
        try:
            user_response = request.data.get('user_response', True)
            update_data = {
                'status': 'completed',
                'user_response': user_response,
                'user_response_time': datetime.now().isoformat(),
                'completion_checked': True,
                'updated_at': datetime.now().isoformat()
            }
            
            success = task_manager.update_task(pk, update_data)
            if success:
                # Log analytics
                analytics_manager.log_event({
                    'event_type': 'task_completed',
                    'timestamp': datetime.now(),
                    'task_id': pk,
                    'user_response': user_response
                })
                
                # Create reminder record
                reminder_manager.create_reminder({
                    'task_id': pk,
                    'reminder_type': 'post_task',
                    'message': f"Task marked as completed",
                    'user_response': user_response,
                    'sent_at': datetime.now().isoformat()
                })
                
                return Response({'message': 'Task marked as completed!'})
            else:
                return Response({'error': 'Failed to mark task as completed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def pending_tasks(self, request):
        """Get all pending tasks."""
        try:
            tasks = task_manager.get_tasks_by_status('pending')
            for task in tasks:
                task['id'] = str(task['_id'])
                del task['_id']
            return Response(tasks)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def overdue_tasks(self, request):
        """Get all overdue tasks."""
        try:
            tasks = task_manager.get_tasks_by_status('overdue')
            for task in tasks:
                task['id'] = str(task['_id'])
                del task['_id']
            return Response(tasks)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def completed_tasks(self, request):
        """Get all completed tasks."""
        try:
            tasks = task_manager.get_tasks_by_status('completed')
            for task in tasks:
                task['id'] = str(task['_id'])
                del task['_id']
            return Response(tasks)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def today_tasks(self, request):
        """Get all tasks for today."""
        try:
            today = datetime.now().date()
            start_of_day = datetime.combine(today, datetime.min.time())
            end_of_day = datetime.combine(today, datetime.max.time())
            
            tasks = task_manager.get_tasks_by_date_range(start_of_day, end_of_day)
            for task in tasks:
                task['id'] = str(task['_id'])
                del task['_id']
            return Response(tasks)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get task summary for scheduling purposes."""
        try:
            all_tasks = task_manager.get_all_tasks()
            
            pending_tasks = len([t for t in all_tasks if t.get('status') == 'pending'])
            completed_tasks = len([t for t in all_tasks if t.get('status') == 'completed'])
            overdue_tasks = len([t for t in all_tasks if t.get('status') == 'overdue'])
            
            return Response({
                'pending_tasks': pending_tasks,
                'completed_tasks': completed_tasks,
                'overdue_tasks': overdue_tasks,
                'total_tasks': len(all_tasks)
            })
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['post'])
    def parse_natural_language(self, request):
        """Parse natural language input into task data."""
        user_input = request.data.get('input', '')
        
        if not user_input.strip():
            return Response(
                {'error': 'Input is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Parse the natural language input
            parsed_data = task_parser.parse_task_input(user_input)
            
            if parsed_data:
                return Response(parsed_data, status=status.HTTP_200_OK)
            else:
                return Response(
                    {'error': 'Failed to parse input'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
        except Exception as e:
            return Response(
                {'error': f'Parsing error: {str(e)}'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
class TaskReminderViewSet(viewsets.ViewSet):
    """ViewSet for viewing task reminders using MongoDB."""
    
    def list(self, request):
        """Get all reminders."""
        try:
            reminders = reminder_manager.get_all_reminders()
            for reminder in reminders:
                reminder['id'] = str(reminder['_id'])
                del reminder['_id']
            return Response(reminders)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def retrieve(self, request, pk=None):
        """Get reminders for a specific task."""
        try:
            reminders = reminder_manager.get_reminders_by_task(pk)
            for reminder in reminders:
                reminder['id'] = str(reminder['_id'])
                del reminder['_id']
            return Response(reminders)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
