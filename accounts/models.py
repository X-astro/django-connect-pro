from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings


class User(AbstractUser):
    ROLE_CHOICES = (
        ("client", "Client"),
        ("developer", "Developer"),
    )

    role = models.CharField(max_length=20, choices=ROLE_CHOICES)

    MEMBERSHIP_CHOICES = (
        ("free", "Free"),
        ("plus", "Plus"),
        ("pro", "Pro"),
    )
    membership_plan = models.CharField(
        max_length=10, choices=MEMBERSHIP_CHOICES, default="free"
    )

    def daily_connection_limit(self):
        """Limit based on membership tier."""
        limits = {
            "free": 2,
            "plus": 5,
            "pro": None,  # unlimited
        }
        return limits[self.membership_plan]

    def __str__(self):
        return self.username


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )

    headline = models.CharField(max_length=120, blank=True)
    bio = models.TextField(blank=True)
    skills = models.JSONField(default=list, blank=True)  
    goals = models.TextField(blank=True)
    experience = models.JSONField(default=list, blank=True)
    location = models.CharField(max_length=120, blank=True)
    profile_picture = models.ImageField(
        upload_to="profiles/", null=True, blank=True
    )
    profile_views = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.user.username}'s Profile"
