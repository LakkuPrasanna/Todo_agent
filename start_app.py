"""
Startup script for the Agentic To-Do Assistant.
This script starts both the Django backend and Streamlit frontend.
"""

import subprocess
import sys
import os
import time
import signal
from pathlib import Path

def start_django_server():
    """Start the Django development server."""
    print("🚀 Starting Django backend server...")
    
    # Change to backend directory
    backend_dir = Path(__file__).parent / "backend"
    
    # Start Django server
    django_process = subprocess.Popen(
        [sys.executable, "manage.py", "runserver", "8000"],
        cwd=backend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    return django_process

def start_streamlit_app():
    """Start the Streamlit frontend."""
    print("🎨 Starting Streamlit frontend...")
    
    # Change to frontend directory
    frontend_dir = Path(__file__).parent / "frontend"
    
    # Start Streamlit app
    streamlit_process = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", "8501"],
        cwd=frontend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    return streamlit_process

def start_scheduler():
    """Start the task scheduler."""
    print("⏰ Starting task scheduler...")
    
    # Change to backend directory
    backend_dir = Path(__file__).parent / "backend"
    
    # Start scheduler
    scheduler_process = subprocess.Popen(
        [sys.executable, "manage.py", "startscheduler"],
        cwd=backend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    return scheduler_process

def main():
    """Main startup function."""
    print("=" * 60)
    print("🤖 Agentic To-Do Assistant - Starting Up")
    print("=" * 60)
    
    processes = []
    
    try:
        # Start Django server
        django_process = start_django_server()
        processes.append(("Django", django_process))
        
        # Wait a bit for Django to start
        time.sleep(3)
        
        # Start Streamlit app
        streamlit_process = start_streamlit_app()
        processes.append(("Streamlit", streamlit_process))
        
        # Wait a bit for Streamlit to start
        time.sleep(3)
        
        # Start scheduler
        scheduler_process = start_scheduler()
        processes.append(("Scheduler", scheduler_process))
        
        print("\n✅ All services started successfully!")
        print("\n📋 Service URLs:")
        print("   • Django API: http://localhost:8000")
        print("   • Streamlit UI: http://localhost:8501")
        print("   • Django Admin: http://localhost:8000/admin")
        print("\n⏹️  Press Ctrl+C to stop all services")
        
        # Wait for processes
        while True:
            time.sleep(1)
            
            # Check if any process has died
            for name, process in processes:
                if process.poll() is not None:
                    print(f"❌ {name} process has stopped unexpectedly")
                    return
            
    except KeyboardInterrupt:
        print("\n🛑 Shutting down services...")
        
        # Stop all processes
        for name, process in processes:
            print(f"   Stopping {name}...")
            process.terminate()
            
            # Wait for graceful shutdown
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                print(f"   Force killing {name}...")
                process.kill()
        
        print("✅ All services stopped")
    
    except Exception as e:
        print(f"❌ Error starting services: {e}")
        
        # Clean up processes
        for name, process in processes:
            process.terminate()

if __name__ == "__main__":
    main()
