from django.db.models.signals import post_save, post_migrate
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile, Message
from django.conf import settings
from allauth.socialaccount.models import SocialApp, SocialAccount
from django.contrib.sites.models import Site

@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        profile = UserProfile.objects.create(user=instance)
        profile.display_name = f"{instance.first_name} {instance.last_name}".strip()
        profile.save()

@receiver(post_migrate)
def create_google_social_app(sender, **kwargs):
    if sender.name != "allauth.socialaccount":
        return

    site = Site.objects.get(id=settings.SITE_ID)

    if not SocialApp.objects.filter(provider="google").exists():
        app = SocialApp.objects.create(
            provider="google",
            name="Google OAuth Auto",
            client_id=settings.GOOGLE_CLIENT_ID,
            secret=settings.GOOGLE_CLIENT_SECRET,
        )
        app.sites.add(site)
        print("google auth created")