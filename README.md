# Agentic To-Do Assistant

A comprehensive task management system with AI-powered natural language processing, automated reminders, and real-time tracking.

## 🚀 Features

- **Natural Language Task Creation**: Use Groq LLM to parse natural language input into structured tasks
- **Automated Reminders**: Pre-task reminders (5 minutes before) and post-task completion checks (1 hour after)
- **Interactive Frontend**: Beautiful Streamlit interface for task management
- **Real-time Analytics**: Track completion rates and task statistics
- **MongoDB Integration**: Store analytics and user preferences
- **Evening Summaries**: Daily summaries of completed and pending tasks

## 🛠️ Tech Stack

- **Backend**: Django + Django REST Framework
- **Frontend**: Streamlit
- **Database**: MongoDB (Primary Database)
- **Scheduler**: APScheduler
- **LLM**: Groq (Llama 3)
- **Environment**: Python-dotenv

## 📦 Installation

1. **Clone or download the project**
2. **Run the setup script**:
   ```bash
   python setup.py
   ```

3. **Configure environment**:
   - Edit `.env` file with your settings
   - Get a Groq API key from [console.groq.com](https://console.groq.com/)
   - Install MongoDB (REQUIRED - primary database)

4. **Start the application**:
   ```bash
   python start_app.py
   ```

## 🔧 Manual Setup

If you prefer manual setup:

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Setup Django**:
   ```bash
   cd backend
   python manage.py makemigrations
   python manage.py migrate
   python manage.py createsuperuser
   ```

3. **Start services**:
   ```bash
   # Terminal 1 - Django API
   cd backend
   python manage.py runserver 8000
   
   # Terminal 2 - Task Scheduler
   cd backend
   python manage.py startscheduler
   
   # Terminal 3 - Streamlit Frontend
   cd frontend
   streamlit run app.py --server.port 8501
   ```

## 📋 Usage

### Creating Tasks

1. **Natural Language**: Describe your task in plain English
   - "Buy groceries at 3 PM today"
   - "Call mom tomorrow morning - high priority"
   - "Finish project report by Friday"

2. **Manual Input**: Use the form for precise control

### Task Management

- **View Tasks**: See all tasks with filtering and sorting options
- **Mark Complete**: Click the complete button or respond to reminders
- **Priority Levels**: High (🔴), Medium (🟡), Low (🟢)
- **Status Tracking**: Pending, Completed, Overdue

### Reminders

- **Pre-task Reminders**: Sent 5 minutes before scheduled time
- **Post-task Reminders**: Sent 1 hour after scheduled time with Yes/No options
- **Evening Summary**: Daily summary at 8 PM (configurable)

## 🔗 API Endpoints

- `GET /api/tasks/` - List all tasks
- `POST /api/tasks/` - Create new task
- `GET /api/tasks/{id}/` - Get specific task
- `PATCH /api/tasks/{id}/` - Update task
- `POST /api/tasks/{id}/mark_completed/` - Mark task as completed
- `POST /api/tasks/parse_natural_language/` - Parse natural language input
- `GET /api/tasks/summary/` - Get task statistics

## ⚙️ Configuration

Edit `.env` file:

```env
# Django Settings
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# MongoDB Settings (REQUIRED - Primary Database)
MONGODB_URI=mongodb://localhost:27017/todo_assistant
MONGODB_DATABASE=todo_assistant

# Groq API Settings
GROQ_API_KEY=your-groq-api-key

# Scheduler Settings
PRE_TASK_REMINDER_MINUTES=5
POST_TASK_REMINDER_HOURS=1
EVENING_SUMMARY_HOUR=20
```

## 🏗️ Project Structure

```
todo_agent/
├── backend/
│   ├── todo_project/          # Django project settings
│   ├── todo_app/              # Django app
│   │   ├── models.py          # Task and reminder models
│   │   ├── views.py            # REST API views
│   │   ├── serializers.py     # API serializers
│   │   ├── groq_parser.py     # Natural language parsing
│   │   ├── mongodb_utils.py   # MongoDB integration
│   │   ├── scheduler.py       # APScheduler implementation
│   │   └── management/        # Django management commands
│   └── manage.py
├── frontend/
│   └── app.py                 # Streamlit application
├── scripts/                   # Utility scripts
├── requirements.txt           # Python dependencies
├── setup.py                  # Setup script
├── start_app.py              # Startup script
└── env_template.txt          # Environment template
```

## 🔄 How Reminders Work

### Pre-task Reminders
- **When**: 5 minutes before scheduled task time
- **Purpose**: Notify user about upcoming task
- **Example**: "🔔 Reminder: 'Buy groceries' is scheduled in 5 minutes at 15:00"

### Post-task Reminders
- **When**: 1 hour after scheduled task time
- **Purpose**: Check if task was completed
- **Example**: "❓ Task Check: Did you complete 'Buy groceries'? Please respond Yes or No."
- **Actions**: Yes → Mark completed, No → Mark not completed

### Evening Summary
- **When**: 8 PM daily (configurable)
- **Purpose**: Daily overview of task completion
- **Content**: Completed, pending, and overdue tasks

## 🧪 Testing

1. **Create a test task**:
   ```bash
   curl -X POST http://localhost:8000/api/tasks/ \
     -H "Content-Type: application/json" \
     -d '{"title": "Test Task", "scheduled_time": "2024-01-15T14:00:00Z", "priority": "medium"}'
   ```

2. **Parse natural language**:
   ```bash
   curl -X POST http://localhost:8000/api/tasks/parse_natural_language/ \
     -H "Content-Type: application/json" \
     -d '{"input": "Buy milk at 3 PM today"}'
   ```

## 🐛 Troubleshooting

### Common Issues

1. **Django API not accessible**:
   - Check if Django server is running on port 8000
   - Verify CORS settings in `settings.py`

2. **Groq API errors**:
   - Verify API key in `.env` file
   - Check Groq API quota and limits

3. **MongoDB connection issues**:
   - Ensure MongoDB is running (REQUIRED)
   - Check connection string in `.env`
   - MongoDB is the primary database - app won't work without it

4. **Scheduler not working**:
   - Check if scheduler process is running
   - Verify APScheduler configuration

### Logs

- Django logs: Check terminal running Django server
- Scheduler logs: Check terminal running scheduler
- Streamlit logs: Check terminal running Streamlit

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is open source and available under the MIT License.

## 🆘 Support

For issues and questions:
1. Check the troubleshooting section
2. Review the logs
3. Create an issue with detailed information

---

**Happy task managing! 🎉**
