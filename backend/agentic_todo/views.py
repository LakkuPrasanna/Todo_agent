import os
import json
from django.http import JsonResponse, HttpRequest
from django.views.decorators.csrf import csrf_exempt
from pymongo import MongoClient

from .central_agent import CentralAgent
from .storage_agent import StorageAgent
from .summarizer_agent import SummarizerAgent


def get_mongo_client():
    uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017')
    return MongoClient(uri)


def db_name():
    return os.getenv('MONGODB_DATABASE', 'AgenticTodo')


@csrf_exempt
def test_scheduler_view(request: HttpRequest):
    """Test endpoint to check scheduler status"""
    from .scheduler_agent import SchedulerAgent
    from datetime import datetime, timedelta
    
    client = get_mongo_client()
    scheduler = SchedulerAgent(client, db_name())
    
    # Schedule a test notification 30 seconds from now
    test_time = datetime.now() + timedelta(seconds=30)
    test_task = {
        "_id": "test_task_123",
        "title": "Test Notification",
        "description": "This is a test notification",
        "scheduled_for": test_time.isoformat()
    }
    
    scheduler.ensure_job_for_task(test_task)
    
    return JsonResponse({
        "message": f"Test notification scheduled for {test_time}",
        "scheduler_running": scheduler._scheduler.running if scheduler._scheduler else False,
        "current_time": datetime.now().isoformat(),
        "test_time": test_time.isoformat()
    })

@csrf_exempt
def debug_scheduler_view(request: HttpRequest):
    """Debug endpoint to check scheduler jobs"""
    from .scheduler_agent import SchedulerAgent
    from datetime import datetime
    
    client = get_mongo_client()
    scheduler = SchedulerAgent(client, db_name())
    
    # Get all scheduled jobs
    jobs = []
    if scheduler._scheduler:
        for job in scheduler._scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger)
            })
    
    return JsonResponse({
        "current_time": datetime.now().isoformat(),
        "scheduler_running": scheduler._scheduler.running if scheduler._scheduler else False,
        "total_jobs": len(jobs),
        "jobs": jobs
    })

@csrf_exempt
def interactive_reminders_view(request: HttpRequest):
    """Handle interactive reminders - GET pending, POST response"""
    from .interactive_reminder_agent import InteractiveReminderAgent
    
    client = get_mongo_client()
    interactive_agent = InteractiveReminderAgent(client, db_name())
    
    if request.method == 'GET':
        # Get all pending interactive reminders
        reminders = interactive_agent.get_pending_reminders()
        return JsonResponse({'reminders': reminders}, safe=False)
    
    elif request.method == 'POST':
        # Process user response to interactive reminder
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = request.POST.dict()
        
        reminder_id = data.get('reminder_id')
        response = data.get('response')
        
        if not reminder_id or not response:
            return JsonResponse({'error': 'reminder_id and response are required'}, status=400)
        
        result = interactive_agent.process_user_response(reminder_id, response)
        return JsonResponse(result, safe=False)
    
    return JsonResponse({'detail': 'Method not allowed'}, status=405)

@csrf_exempt
def interactive_reminder_detail_view(request: HttpRequest, reminder_id: str):
    """Get specific interactive reminder by ID"""
    from .interactive_reminder_agent import InteractiveReminderAgent
    
    client = get_mongo_client()
    interactive_agent = InteractiveReminderAgent(client, db_name())
    
    if request.method == 'GET':
        reminder = interactive_agent.get_reminder_by_id(reminder_id)
        if reminder:
            return JsonResponse(reminder, safe=False)
        else:
            return JsonResponse({'error': 'Reminder not found'}, status=404)
    
    return JsonResponse({'detail': 'Method not allowed'}, status=405)

@csrf_exempt
def central_view(request: HttpRequest):
    if request.method != 'POST':
        return JsonResponse({'detail': 'Method not allowed'}, status=405)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        data = request.POST.dict()
    message = data.get('message', '')

    client = get_mongo_client()
    agent = CentralAgent(client, db_name())
    result = agent.route(message)
    return JsonResponse(result, safe=False)


def tasks_view(request: HttpRequest):
    client = get_mongo_client()
    storage = StorageAgent(client, db_name())
    if request.method == 'GET':
        tasks = storage.list_tasks()
        return JsonResponse({'tasks': tasks}, safe=False)
    return JsonResponse({'detail': 'Method not allowed'}, status=405)


@csrf_exempt
def task_detail_view(request: HttpRequest, task_id: str):
    client = get_mongo_client()
    storage = StorageAgent(client, db_name())
    if request.method == 'PATCH':
        try:
            body = json.loads(request.body.decode('utf-8'))
        except Exception:
            body = {}
        status = body.get('status')
        if status not in {'pending', 'completed'}:
            return JsonResponse({'detail': 'Invalid status'}, status=400)
        updated = storage.update_task_status(task_id, status)
        return JsonResponse(updated, safe=False)
    return JsonResponse({'detail': 'Method not allowed'}, status=405)


def summary_view(request: HttpRequest):
    client = get_mongo_client()
    summarizer = SummarizerAgent(client, db_name())
    if request.method == 'GET':
        latest = summarizer.db['summaries'].find_one(sort=[('created_at', -1)])
        if latest:
            latest['_id'] = str(latest['_id'])
            return JsonResponse(latest, safe=False)
        # If no summary exists yet, create one
        summary = summarizer.generate_summary()
        return JsonResponse(summary, safe=False)
    return JsonResponse({'detail': 'Method not allowed'}, status=405)


