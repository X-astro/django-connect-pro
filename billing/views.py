from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def subscription(request):
    """Render the subscription/plan selection page; login_required ensures unauthenticated users are redirected with ?next."""
    plans = [
        {
            "slug": "free",
            "name": "Free",
            "price": "$0",
            "tagline": "Perfect for getting started",
            "features": ["2 connections per day", "Basic profile", "Real-time messaging"],
            "cta": "Get Started",
            "highlight": False,
        },
        {
            "slug": "plus",
            "name": "Plus",
            "price": "$19",
            "tagline": "For active networkers",
            "features": [
                "5 connections per day",
                "Enhanced profile",
                "Priority support",
                "Advanced analytics",
            ],
            "cta": "Upgrade to Plus",
            "highlight": True,
        },
        {
            "slug": "pro",
            "name": "Pro",
            "price": "$49",
            "tagline": "For power networkers",
            "features": [
                "Unlimited connections",
                "Premium profile badge",
                "24/7 priority support",
                "Advanced features",
            ],
            "cta": "Go Pro",
            "highlight": False,
        },
    ]
    return render(
        request,
        "billing/subscription.html",
        {"plans": plans, "current_plan": getattr(request.user, "membership_plan", "free")},
    )
