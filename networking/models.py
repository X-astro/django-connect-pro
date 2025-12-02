from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL

class Connection(models.Model):
    from_user = models.ForeignKey(
        User, related_name="sent_connections", on_delete=models.CASCADE
    )
    to_user = models.ForeignKey(
        User, related_name="received_connections", on_delete=models.CASCADE
    )

    created_at = models.DateTimeField(auto_now_add=True)

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
    )

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")

    class Meta:
        unique_together = ("from_user", "to_user")

    def __str__(self):
        return f"{self.from_user} → {self.to_user} ({self.status})"

class DailyConnectionUsage(models.Model):
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE)
    date = models.DateField()
    count = models.IntegerField(default=0)

    class Meta:
        unique_together = ("user", "date")


class ConnectionNotification(models.Model):
    user = models.ForeignKey("accounts.User", related_name="connection_notifications", on_delete=models.CASCADE)
    from_user = models.ForeignKey("accounts.User", related_name="sent_connection_notifications", on_delete=models.CASCADE)
    connection = models.ForeignKey(Connection, on_delete=models.CASCADE)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Notification to {self.user} from {self.from_user}"
