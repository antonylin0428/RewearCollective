from .models import Notification

def notifications_context(request):
    if not request.user.is_authenticated:
        return {}

    unread = Notification.objects.filter(
        recipient=request.user, is_read=False
    )

    return {
        "notifications_unread_count": unread.count(),
        "notifications_latest_unread": unread[:5],
    }
