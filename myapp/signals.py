from django.db.models.signals import post_save, post_migrate
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile, Message
from django.conf import settings
from allauth.socialaccount.models import SocialApp, SocialAccount
from django.contrib.sites.models import Site
from .utils_notifications import create_notification
from django.urls import reverse


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if instance.is_staff or instance.is_superuser:
        profile, _ = UserProfile.objects.get_or_create(user=instance)
        if profile.role != 'admin':
            profile.role = 'admin'
            profile.save()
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

@receiver(post_save, sender=Message)
def notify_new_message(sender, instance, created, **kwargs):
    if not created:
        return

    recipient = instance.recipient
    actor = instance.sender
    convo = instance.conversation

    if recipient == convo.user_a:
        other_user = convo.user_b
    else:
        other_user = convo.user_a

    url = reverse("messages_thread", args=[other_user.id])

    create_notification(
        recipient=recipient,
        actor=actor,
        verb="sent you a message",
        target=instance,
        url=url,
    )