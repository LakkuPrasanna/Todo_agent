from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'tasks', views.TaskViewSet, basename='task')
router.register(r'reminders', views.TaskReminderViewSet, basename='reminder')

urlpatterns = [
    path('', include(router.urls)),
]
