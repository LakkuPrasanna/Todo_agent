"""
Streamlit frontend for the Agentic To-Do Assistant.
This provides a user-friendly interface for managing tasks and responding to reminders.
"""

import streamlit as st
import requests
import json
from datetime import datetime, timedelta
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
# streamlit_components not needed for this app
import time

# Configuration
API_BASE_URL = "http://localhost:8000/api"
STREAMLIT_PORT = 8501

# Page configuration
st.set_page_config(
    page_title="Agentic To-Do Assistant",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .task-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
        border-left: 4px solid #1f77b4;
    }
    .completed-task {
        border-left-color: #28a745;
        background-color: #d4edda;
    }
    .overdue-task {
        border-left-color: #dc3545;
        background-color: #f8d7da;
    }
    .high-priority {
        border-left-color: #ff6b6b;
    }
    .medium-priority {
        border-left-color: #ffa726;
    }
    .low-priority {
        border-left-color: #66bb6a;
    }
    .reminder-box {
        background-color: #fff3cd;
        border: 1px solid #ffeaa7;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

def init_session_state():
    """Initialize session state variables."""
    if 'tasks' not in st.session_state:
        st.session_state.tasks = []
    if 'reminders' not in st.session_state:
        st.session_state.reminders = []
    if 'last_refresh' not in st.session_state:
        st.session_state.last_refresh = datetime.now()

def fetch_tasks():
    """Fetch tasks from the Django API."""
    try:
        response = requests.get(f"{API_BASE_URL}/tasks/")
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Error fetching tasks: {response.status_code}")
            return []
    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to the Django API. Make sure the backend is running.")
        return []
    except Exception as e:
        st.error(f"Error fetching tasks: {e}")
        return []

def fetch_task_summary():
    """Fetch task summary from the Django API."""
    try:
        response = requests.get(f"{API_BASE_URL}/tasks/summary/")
        if response.status_code == 200:
            return response.json()
        else:
            return {}
    except:
        return {}

def create_task(task_data):
    """Create a new task via the Django API."""
    try:
        response = requests.post(f"{API_BASE_URL}/tasks/", json=task_data)
        if response.status_code == 201:
            return True, "Task created successfully!"
        else:
            return False, f"Error creating task: {response.text}"
    except Exception as e:
        return False, f"Error creating task: {e}"

def update_task(task_id, update_data):
    """Update a task via the Django API."""
    try:
        response = requests.patch(f"{API_BASE_URL}/tasks/{task_id}/", json=update_data)
        if response.status_code == 200:
            return True, "Task updated successfully!"
        else:
            return False, f"Error updating task: {response.text}"
    except Exception as e:
        return False, f"Error updating task: {e}"

def mark_task_completed(task_id, user_response=True):
    """Mark a task as completed via the Django API."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/tasks/{task_id}/mark_completed/",
            json={"user_response": user_response}
        )
        if response.status_code == 200:
            return True, "Task marked as completed!"
        else:
            return False, f"Error marking task as completed: {response.text}"
    except Exception as e:
        return False, f"Error marking task as completed: {e}"

def parse_natural_language_input(user_input):
    """Parse natural language input using Groq integration."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/tasks/parse_natural_language/",
            json={"input": user_input}
        )
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except:
        return None

def display_task_card(task):
    """Display a task as a card."""
    priority_colors = {
        'high': 'high-priority',
        'medium': 'medium-priority',
        'low': 'low-priority'
    }
    
    status_colors = {
        'completed': 'completed-task',
        'overdue': 'overdue-task',
        'pending': ''
    }
    
    priority_icons = {
        'high': '🔴',
        'medium': '🟡',
        'low': '🟢'
    }
    
    status_icons = {
        'completed': '✅',
        'overdue': '⚠️',
        'pending': '⏳'
    }
    
    # Safely get task fields with defaults
    priority = task.get('priority', 'medium')
    status = task.get('status', 'pending')
    title = task.get('title', 'Untitled Task')
    description = task.get('description', 'No description')
    scheduled_time = task.get('scheduled_time', '')
    
    card_class = f"task-card {priority_colors.get(priority, '')} {status_colors.get(status, '')}"
    
    with st.container():
        # Format scheduled time safely
        try:
            if scheduled_time:
                formatted_time = datetime.fromisoformat(scheduled_time.replace('Z', '+00:00')).strftime('%Y-%m-%d %H:%M')
            else:
                formatted_time = 'Not scheduled'
        except:
            formatted_time = 'Invalid time'
        
        st.markdown(f"""
        <div class="{card_class}">
            <h4>{status_icons.get(status, '')} {title} {priority_icons.get(priority, '')}</h4>
            <p><strong>Description:</strong> {description}</p>
            <p><strong>Scheduled:</strong> {formatted_time}</p>
            <p><strong>Priority:</strong> {priority.title()}</p>
            <p><strong>Status:</strong> {status.title()}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Action buttons
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if status != 'completed':
                if st.button(f"✅ Complete", key=f"complete_{task.get('id', 'unknown')}"):
                    success, message = mark_task_completed(task.get('id', ''), True)
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
        
        with col2:
            if status == 'completed':
                if st.button(f"↩️ Undo", key=f"undo_{task.get('id', 'unknown')}"):
                    success, message = update_task(task.get('id', ''), {"status": "pending"})
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
        
        with col3:
            if st.button(f"🗑️ Delete", key=f"delete_{task.get('id', 'unknown')}"):
                # Add delete functionality here
                st.warning("Delete functionality not implemented yet")

def display_reminder_interface():
    """Display interface for responding to post-task reminders."""
    st.markdown("## 🔔 Post-Task Reminders")
    
    # Fetch tasks that need post-task reminders
    try:
        response = requests.get(f"{API_BASE_URL}/tasks/")
        if response.status_code == 200:
            tasks = response.json()
            reminder_tasks = [task for task in tasks if not task.get('completion_checked', True)]
            
            if reminder_tasks:
                st.markdown("### Tasks requiring completion check:")
                
                for task in reminder_tasks:
                    st.markdown(f"""
                    <div class="reminder-box">
                        <h4>❓ Did you complete: "{task['title']}"?</h4>
                        <p><strong>Scheduled:</strong> {datetime.fromisoformat(task['scheduled_time'].replace('Z', '+00:00')).strftime('%Y-%m-%d %H:%M')}</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        if st.button(f"✅ Yes, I completed it", key=f"yes_{task['id']}"):
                            success, message = mark_task_completed(task['id'], True)
                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.error(message)
                    
                    with col2:
                        if st.button(f"❌ No, I didn't complete it", key=f"no_{task['id']}"):
                            success, message = mark_task_completed(task['id'], False)
                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.error(message)
                    
                    st.markdown("---")
            else:
                st.success("🎉 No pending reminders! All tasks are up to date.")
    except Exception as e:
        st.error(f"Error fetching reminder tasks: {e}")

def display_dashboard():
    """Display the main dashboard."""
    st.markdown('<h1 class="main-header">📝 Agentic To-Do Assistant</h1>', unsafe_allow_html=True)
    
    # Load tasks if not already loaded or refresh every 30 seconds
    if not st.session_state.tasks or (datetime.now() - st.session_state.last_refresh).seconds > 30:
        st.session_state.tasks = fetch_tasks()
        st.session_state.last_refresh = datetime.now()
    
    # Sidebar
    with st.sidebar:
        st.markdown("## 📊 Quick Stats")
        
        summary = fetch_task_summary()
        if summary:
            st.metric("Pending Tasks", summary.get('pending_tasks', 0))
            st.metric("Completed Tasks", summary.get('completed_tasks', 0))
            st.metric("Overdue Tasks", summary.get('overdue_tasks', 0))
            st.metric("Total Tasks", summary.get('total_tasks', 0))
        
        st.markdown("---")
        
        # Refresh button
        if st.button("🔄 Refresh Data"):
            st.session_state.tasks = fetch_tasks()
            st.session_state.last_refresh = datetime.now()
            st.rerun()
    
    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📋 All Tasks", "➕ Add Task", "🔔 Reminders", "📈 Analytics"])
    
    with tab1:
        st.markdown("## 📋 All Tasks")
        
        # Filter options
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status_filter = st.selectbox("Filter by Status", ["All", "Pending", "Completed", "Overdue"])
        
        with col2:
            priority_filter = st.selectbox("Filter by Priority", ["All", "High", "Medium", "Low"])
        
        with col3:
            sort_by = st.selectbox("Sort by", ["Scheduled Time", "Priority", "Status", "Created"])
        
        # Display tasks
        tasks = st.session_state.tasks
        
        if tasks:
            # Apply filters
            if status_filter != "All":
                tasks = [task for task in tasks if task['status'].lower() == status_filter.lower()]
            
            if priority_filter != "All":
                tasks = [task for task in tasks if task['priority'].lower() == priority_filter.lower()]
            
            # Apply sorting
            if sort_by == "Scheduled Time":
                tasks.sort(key=lambda x: x['scheduled_time'])
            elif sort_by == "Priority":
                priority_order = {'high': 3, 'medium': 2, 'low': 1}
                tasks.sort(key=lambda x: priority_order.get(x['priority'], 0), reverse=True)
            elif sort_by == "Status":
                status_order = {'overdue': 3, 'pending': 2, 'completed': 1}
                tasks.sort(key=lambda x: status_order.get(x['status'], 0), reverse=True)
            elif sort_by == "Created":
                tasks.sort(key=lambda x: x['created_at'], reverse=True)
            
            # Display tasks
            for task in tasks:
                display_task_card(task)
        else:
            st.info("No tasks found. Create your first task in the 'Add Task' tab!")
    
    with tab2:
        st.markdown("## ➕ Add New Task")
        
        # Natural language input
        st.markdown("### 🤖 Natural Language Input")
        st.markdown("Describe your task in natural language, and I'll parse it for you!")
        
        natural_input = st.text_area(
            "Describe your task:",
            placeholder="e.g., 'Buy groceries at 3 PM today' or 'Call mom tomorrow morning - high priority'",
            height=100
        )
        
        if st.button("🧠 Parse with AI"):
            if natural_input.strip():
                parsed_data = parse_natural_language_input(natural_input)
                if parsed_data:
                    st.success("✅ Task parsed successfully!")
                    st.json(parsed_data)
                    
                    if st.button("💾 Create Task"):
                        success, message = create_task(parsed_data)
                        if success:
                            st.success(message)
                            st.session_state.tasks = fetch_tasks()
                            st.rerun()
                        else:
                            st.error(message)
                else:
                    st.error("❌ Failed to parse task. Please try manual input below.")
            else:
                st.warning("Please enter a task description.")
        
        st.markdown("---")
        
        # Manual input form
        st.markdown("### ✏️ Manual Input")
        
        with st.form("task_form"):
            title = st.text_input("Task Title *", placeholder="Enter task title")
            description = st.text_area("Description", placeholder="Enter task description (optional)")
            
            col1, col2 = st.columns(2)
            
            with col1:
                priority = st.selectbox("Priority", ["low", "medium", "high"])
            
            with col2:
                scheduled_date = st.date_input("Scheduled Date", value=datetime.now().date())
                scheduled_time = st.time_input("Scheduled Time", value=datetime.now().time())
            
            submitted = st.form_submit_button("Create Task")
            
            if submitted:
                if title.strip():
                    scheduled_datetime = datetime.combine(scheduled_date, scheduled_time)
                    
                    task_data = {
                        "title": title,
                        "description": description,
                        "priority": priority,
                        "scheduled_time": scheduled_datetime.isoformat()
                    }
                    
                    success, message = create_task(task_data)
                    if success:
                        st.success(message)
                        st.session_state.tasks = fetch_tasks()
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Please enter a task title.")
    
    with tab3:
        display_reminder_interface()
    
    with tab4:
        st.markdown("## 📈 Analytics")
        
        summary = fetch_task_summary()
        if summary:
            # Create charts
            col1, col2 = st.columns(2)
            
            with col1:
                # Task status pie chart
                status_data = {
                    'Pending': summary.get('pending_tasks', 0),
                    'Completed': summary.get('completed_tasks', 0),
                    'Overdue': summary.get('overdue_tasks', 0)
                }
                
                fig_pie = px.pie(
                    values=list(status_data.values()),
                    names=list(status_data.keys()),
                    title="Task Status Distribution"
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            
            with col2:
                # Completion rate gauge
                total_tasks = summary.get('total_tasks', 1)
                completed_tasks = summary.get('completed_tasks', 0)
                completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
                
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=completion_rate,
                    domain={'x': [0, 1], 'y': [0, 1]},
                    title={'text': "Completion Rate (%)"},
                    gauge={'axis': {'range': [None, 100]},
                           'bar': {'color': "darkblue"},
                           'steps': [{'range': [0, 50], 'color': "lightgray"},
                                    {'range': [50, 80], 'color': "yellow"},
                                    {'range': [80, 100], 'color': "green"}],
                           'threshold': {'line': {'color': "red", 'width': 4},
                                       'thickness': 0.75, 'value': 90}}
                ))
                st.plotly_chart(fig_gauge, use_container_width=True)
            
            # Task timeline
            st.markdown("### 📅 Recent Tasks Timeline")
            tasks = st.session_state.tasks
            if tasks:
                # Create timeline data
                timeline_data = []
                for task in tasks[-10:]:  # Last 10 tasks
                    timeline_data.append({
                        'Task': task.get('title', 'Untitled Task'),
                        'Scheduled': datetime.fromisoformat(task.get('scheduled_time', '').replace('Z', '+00:00')) if task.get('scheduled_time') else datetime.now(),
                        'Status': task.get('status', 'pending'),
                        'Priority': task.get('priority', 'medium')
                    })
                
                if timeline_data:
                    df_timeline = pd.DataFrame(timeline_data)
                    st.dataframe(df_timeline, use_container_width=True)
        else:
            st.info("No analytics data available yet.")

def main():
    """Main application function."""
    init_session_state()
    display_dashboard()

if __name__ == "__main__":
    main()
