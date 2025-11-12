from django.contrib import admin
from django.urls import path
from agentic_todo import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/central/', views.central_view, name='central'),
    path('api/tasks/', views.tasks_view, name='tasks'),
    path('api/tasks/<str:task_id>/', views.task_detail_view, name='task_detail'),
    path('api/summary/', views.summary_view, name='summary'),
    path('api/test-scheduler/', views.test_scheduler_view, name='test_scheduler'),
    path('api/debug-scheduler/', views.debug_scheduler_view, name='debug_scheduler'),
    path('api/interactive-reminders/', views.interactive_reminders_view, name='interactive_reminders'),
    path('api/interactive-reminders/<str:reminder_id>/', views.interactive_reminder_detail_view, name='interactive_reminder_detail'),
]


