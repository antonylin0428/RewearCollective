from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from myapp.models import UserProfile

class Command(BaseCommand):
    help = 'Sync all existing Django admin users to have custom role=admin'

    def handle(self, *args, **kwargs):
        admins = User.objects.filter(is_staff=True)
        for user in admins:
            profile, created = UserProfile.objects.get_or_create(user=user)
            if profile.role != 'admin':
                profile.role = 'admin'
                profile.save()
                self.stdout.write(self.style.SUCCESS(
                    f"Updated {user.username}: role=admin"
                ))
            else:
                self.stdout.write(f"{user.username} already has role=admin")
        self.stdout.write(self.style.SUCCESS("All Django admins synced!"))
