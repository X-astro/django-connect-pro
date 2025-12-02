from celery import shared_task
from django.contrib.auth import get_user_model
from django.db import transaction

from .models import Connection, ConnectionNotification


@shared_task
def notify_connection_request(connection_id, sender_id, target_id):
    """Create a notification for an incoming connection request."""
    User = get_user_model()
    try:
        connection = Connection.objects.get(id=connection_id)
        sender = User.objects.get(id=sender_id)
        target = User.objects.get(id=target_id)
    except (Connection.DoesNotExist, User.DoesNotExist):
        return "Missing records"

    with transaction.atomic():
        ConnectionNotification.objects.update_or_create(
            user=target,
            from_user=sender,
            connection=connection,
            defaults={"is_read": False},
        )
    return "created"
