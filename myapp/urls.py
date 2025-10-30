from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("profile/", views.profile_view, name="profile"),
    path("student/", views.student_resources, name="student_resources"),
    path("admin-panel/", views.admin_panel, name="admin_panel"),
    # Messaging
    path("messages/", views.conversations_list, name="messages_conversations"),
    path("messages/with/<int:user_id>/", views.thread_messages, name="messages_thread"),
    path("messages/<int:conversation_id>/read/", views.mark_read, name="messages_mark_read"),
]
