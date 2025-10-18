from django.conf import settings
from django.db import models

class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    bio = models.TextField(blank=True)
    campus_location = models.CharField(max_length=100, blank=True)
    role = models.CharField(
        max_length=20,
        choices=[("Student", "Student"), ("Admin", "Admin")],
        default="Student"
    )

    def __str__(self):
        return f"{self.user.username} ({self.role})"