from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("profile/", views.profile_view, name="profile"),
    path("student/", views.student_resources, name="student_resources"),
    path("admin-panel/", views.admin_panel, name="admin_panel"),
    path('upload/', views.upload_file, name='upload_file'),
    path('files/', views.file_list, name='file_list'),
    # Messaging
    path("messages/", views.conversations_list, name="messages_conversations"),
    path("messages/with/<int:user_id>/", views.thread_messages, name="messages_thread"),
    path("messages/<int:conversation_id>/read/", views.mark_read, name="messages_mark_read"),
    path("messages/start/", views.start_conversation, name="start_conversation"),

    #profile picture upload
    path("account/avatar/upload/", views.upload_profile_img, name="upload_profile_img"),
    path("account/avatar/from/<int:doc_id>/", views.set_profile_img_from_document, name="set_profile_img_from_document"),     
]
