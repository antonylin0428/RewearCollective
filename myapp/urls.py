from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("profile/", views.profile_view, name="profile"),
    path("student/", views.student_resources, name="student_resources"),
    path("admin-panel/", views.admin_panel, name="admin_panel"),
]
