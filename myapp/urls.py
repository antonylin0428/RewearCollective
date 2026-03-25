from django.urls import path
from . import views

urlpatterns = [
    path("", views.feed, name = "feed"),
    path("profile/", views.profile_view, name="profile"),
    path("profile/delete/", views.delete_profile, name="delete_profile"),
    path("student/", views.student_resources, name="student_resources"),
    path('upload/', views.upload_file, name='upload_file'),
    # Messaging
    path("messages/", views.conversations_list, name="messages_conversations"),
    path("messages/with/<int:user_id>/", views.thread_messages, name="messages_thread"),
    path("messages/<int:conversation_id>/read/", views.mark_read, name="messages_mark_read"),
    path("messages/start/", views.start_conversation, name="start_conversation"),

    #profile picture upload
    path("account/avatar/upload/", views.upload_profile_img, name="upload_profile_img"),
    path("account/avatar/from/<int:doc_id>/", views.set_profile_img_from_document, name="set_profile_img_from_document"),     

    path("feed/", views.feed, name="feed"),
    path("my-posts/", views.my_posts, name="my_posts"),
    path("create-post/", views.create_post, name="create_post"),
    path("edit-post/<int:post_id>/", views.create_post, name="edit_post"),
    path("delete-post/<int:post_id>/", views.delete_post, name="delete_post"),

    #save posts
    path("posts/<int:post_id>/save/", views.toggle_save_post, name="toggle_save_post"),
    path("saved-posts/", views.saved_posts, name="saved_posts"),
    path("posts/<int:post_id>/", views.view_post, name="view_post"),

    path("toggle-availability/<int:post_id>/", views.toggle_availability, name="toggle_availability"),

    #borrow
    path("borrow/<int:post_id>/", views.borrow_item, name="borrow_item"),
    path("borrow/approve/<int:req_id>/", views.approve_borrow, name="approve_borrow"),
    path("borrow/deny/<int:req_id>/", views.deny_borrow, name="deny_borrow"),
    
    #search & filter
    # path('search/', views.search_posts, name='search_posts'),

    #report user
    path('report-user/<int:user_id>/', views.report_user, name='report_user'),

    #report post
    path('report-post/<int:post_id>/', views.report_post, name='report_post'),

    #review post
    path('review-post/<int:post_id>/', views.review_post, name='review_post'),
    path('api/reviews/<int:post_id>/', views.get_reviews_api, name='get_reviews_api'),

    #notifications
    path("notifications/", views.notification_list, name="notifications_list"),
    path("notifications/<int:pk>/read/", views.mark_read, name="notifications_mark_read"),
    path("notifications/read-all/", views.mark_all_read, name="notifications_mark_all"),

    #admin - user suspension
    path("manage-users/", views.admin_user_list, name="admin_user_list"),
    path("manage-users/suspend/<int:user_id>/", views.suspend_user, name="suspend_user"),
    path("manage-users/unsuspend/<int:user_id>/", views.unsuspend_user, name="unsuspend_user"),
    path("suspended/", views.suspended, name="suspended"),
    
    #admin - delete user
    path('manage-users/delete/<int:user_id>/', views.delete_user, name='delete_user'),

    #admin - report management
    path("reports/posts/", views.admin_post_reports, name="admin_post_reports"),
    path("reports/users/", views.admin_user_reports, name="admin_user_reports"),
    path("reports/posts/<int:report_id>/delete/", views.admin_delete_reported_post, name="admin_delete_reported_post"),
    path("reports/posts/<int:report_id>/dismiss/", views.admin_dismiss_post_report, name="admin_dismiss_post_report"),
    path("reports/users/<int:report_id>/suspend/", views.admin_suspend_from_report, name="admin_suspend_from_report"),
    path("reports/users/<int:report_id>/dismiss/", views.admin_dismiss_user_report, name="admin_dismiss_user_report"),

    #tutorial
    path("tutorial/", views.tutorial, name="tutorial"),
]
