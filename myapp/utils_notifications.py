from django.contrib.contenttypes.models import ContentType
from .models import Notification


def create_notification(*, recipient, verb, actor=None, target=None, url=""):
    data = {
        "recipient": recipient,
        "verb": verb,
        "actor": actor,
        "url": url,
    }

    if target is not None:
        data["target_content_type"] = ContentType.objects.get_for_model(target)
        data["target_object_id"] = target.pk

    return Notification.objects.create(**data)