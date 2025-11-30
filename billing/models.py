from django.db import models

# Create your models here.
class SubscriptionEvent(models.Model):
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE)
    event_type = models.CharField(max_length=50)  # activated, renewed, cancelled
    entitlement = models.CharField(max_length=20)
    timestamp = models.DateTimeField(auto_now_add=True)
    raw_payload = models.JSONField()
