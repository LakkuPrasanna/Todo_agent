"""
Test script for the Agentic To-Do Assistant.
This script tests the basic functionality of the system.
"""

import requests
import json
import time
from datetime import datetime, timedelta

API_BASE_URL = "http://localhost:8000/api"

def test_api_connection():
    """Test if the Django API is accessible."""
    print("🔍 Testing API connection...")
    
    try:
        response = requests.get(f"{API_BASE_URL}/tasks/", timeout=5)
        if response.status_code == 200:
            print("✅ API connection successful")
            return True
        else:
            print(f"❌ API returned status code: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API. Make sure Django server is running on port 8000")
        return False
    except Exception as e:
        print(f"❌ API connection error: {e}")
        return False

def test_create_task():
    """Test creating a task."""
    print("\n📝 Testing task creation...")
    
    task_data = {
        "title": "Test Task",
        "description": "This is a test task created by the test script",
        "priority": "medium",
        "scheduled_time": (datetime.now() + timedelta(hours=1)).isoformat()
    }
    
    try:
        response = requests.post(f"{API_BASE_URL}/tasks/", json=task_data)
        if response.status_code == 201:
            task = response.json()
            print(f"✅ Task created successfully: {task['title']}")
            return task['id']
        else:
            print(f"❌ Failed to create task: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error creating task: {e}")
        return None

def test_natural_language_parsing():
    """Test natural language parsing."""
    print("\n🤖 Testing natural language parsing...")
    
    test_inputs = [
        "Buy groceries at 3 PM today",
        "Call mom tomorrow morning - high priority",
        "Finish project report by Friday"
    ]
    
    for test_input in test_inputs:
        try:
            response = requests.post(
                f"{API_BASE_URL}/tasks/parse_natural_language/",
                json={"input": test_input}
            )
            
            if response.status_code == 200:
                parsed_data = response.json()
                print(f"✅ Parsed: '{test_input}'")
                print(f"   → Title: {parsed_data.get('title', 'N/A')}")
                print(f"   → Priority: {parsed_data.get('priority', 'N/A')}")
                print(f"   → Time: {parsed_data.get('scheduled_time', 'N/A')}")
            else:
                print(f"❌ Failed to parse: '{test_input}' - {response.text}")
        except Exception as e:
            print(f"❌ Error parsing '{test_input}': {e}")

def test_task_summary():
    """Test task summary endpoint."""
    print("\n📊 Testing task summary...")
    
    try:
        response = requests.get(f"{API_BASE_URL}/tasks/summary/")
        if response.status_code == 200:
            summary = response.json()
            print("✅ Task summary retrieved:")
            print(f"   • Pending: {summary.get('pending_tasks', 0)}")
            print(f"   • Completed: {summary.get('completed_tasks', 0)}")
            print(f"   • Overdue: {summary.get('overdue_tasks', 0)}")
            print(f"   • Total: {summary.get('total_tasks', 0)}")
        else:
            print(f"❌ Failed to get summary: {response.text}")
    except Exception as e:
        print(f"❌ Error getting summary: {e}")

def test_mark_task_completed(task_id):
    """Test marking a task as completed."""
    if not task_id:
        print("\n⏭️ Skipping completion test (no task ID)")
        return
    
    print(f"\n✅ Testing task completion for task {task_id}...")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/tasks/{task_id}/mark_completed/",
            json={"user_response": True}
        )
        
        if response.status_code == 200:
            print("✅ Task marked as completed successfully")
        else:
            print(f"❌ Failed to mark task as completed: {response.text}")
    except Exception as e:
        print(f"❌ Error marking task as completed: {e}")

def test_mongodb_connection():
    """Test MongoDB connection."""
    print("🍃 Testing MongoDB connection...")
    
    try:
        import sys
        import os
        sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
        
        from todo_app.mongodb_connection import mongodb
        mongodb.connect()
        
        if mongodb.is_connected():
            print("✅ MongoDB connection successful")
            return True
        else:
            print("❌ MongoDB connection failed")
            return False
    except Exception as e:
        print(f"❌ MongoDB connection error: {e}")
        return False

def main():
    """Main test function."""
    print("=" * 60)
    print("🧪 Agentic To-Do Assistant - Test Suite")
    print("=" * 60)
    
    # Test MongoDB connection
    if not test_mongodb_connection():
        print("\n❌ MongoDB tests failed. Make sure MongoDB is running.")
        return
    
    # Test API connection
    if not test_api_connection():
        print("\n❌ API tests failed. Make sure Django server is running.")
        return
    
    # Test task creation
    task_id = test_create_task()
    
    # Test natural language parsing
    test_natural_language_parsing()
    
    # Test task summary
    test_task_summary()
    
    # Test task completion
    test_mark_task_completed(task_id)
    
    # Test Streamlit connection
    test_streamlit_connection()
    
    print("\n" + "=" * 60)
    print("🎉 Test suite completed!")
    print("=" * 60)
    print("\n📋 Next steps:")
    print("1. Open Streamlit UI: http://localhost:8501")
    print("2. Open Django Admin: http://localhost:8000/admin")
    print("3. Create tasks using natural language")
    print("4. Test the reminder system")

if __name__ == "__main__":
    main()
