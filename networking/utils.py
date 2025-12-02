# networking/utils.py
from django.utils import timezone
from django.db.models import Q
from .models import Connection

MEMBERSHIP_LIMITS = {
    "free": 2,
    "plus": 5,
    "pro": None,  
}

def get_daily_limit(user):
    # Reuse the user helper to keep logic in one place
    return getattr(user, "daily_connection_limit", lambda: MEMBERSHIP_LIMITS.get(user.membership_plan, 2))()

def get_connections_made_today(user):
    today = timezone.now().date()
    return Connection.objects.filter(
        from_user=user,
        created_at__date=today,
    ).count()

def get_remaining_connections_today(user):
    limit = get_daily_limit(user)
    if limit is None:
        return None 
    used = get_connections_made_today(user)
    return max(limit - used, 0)
