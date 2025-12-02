import json
import os

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseBadRequest, JsonResponse
from django.views import View
from django.views.generic import TemplateView

from accounts.models import User
from .models import SubscriptionEvent


class SubscriptionView(LoginRequiredMixin, TemplateView):
    """Simple plan picker page."""

    template_name = "billing/subscription.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["plans"] = [
            {
                "slug": "free",
                "name": "Free",
                "price": "$0",
                "amount": "0.00",
                "tagline": "Perfect for getting started",
                "features": [
                    "2 connections per day",
                    "Basic profile",
                    "Real-time messaging",
                ],
                "cta": "Get Started",
                "highlight": False,
            },
            {
                "slug": "plus",
                "name": "Plus",
                "price": "$19",
                "amount": "19.00",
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
                "amount": "49.00",
            },
        ]
        ctx["current_plan"] = getattr(self.request.user, "membership_plan", "free")
        ctx["paypal_client_id"] = os.getenv("PAYPAL_CLIENT_ID", "")
        return ctx


class ActivateSubscriptionView(LoginRequiredMixin, View):
    """Handle subscription confirmation from the client (PayPal)."""

    def post(self, request):
        try:
            payload = json.loads(request.body.decode() or "{}")
        except json.JSONDecodeError:
            return HttpResponseBadRequest("Invalid JSON payload")

        if not isinstance(payload, dict):
            return HttpResponseBadRequest("Payload must be a JSON object")

        plan = (payload.get("plan") or "").strip().lower()
        valid_plans = {choice[0] for choice in User.MEMBERSHIP_CHOICES}
        if plan not in valid_plans:
            return HttpResponseBadRequest("Unknown plan")

        status = (payload.get("status") or payload.get("order_status") or "").lower()
        event_type = payload.get("event_type") or ("activated" if status in {"approved", "completed"} else "updated")
        # For downgrades back to free we treat it as cancelled.
        if plan == "free":
            event_type = "cancelled"

        event_payload = payload if payload else {}
        event_payload.setdefault("username", request.user.username)

        SubscriptionEvent.objects.create(
            user=request.user,
            event_type=event_type,
            entitlement=plan,
            raw_payload=event_payload,
        )

        request.user.membership_plan = plan
        request.user.save(update_fields=["membership_plan"])

        return JsonResponse(
            {
                "status": "ok",
                "plan": plan,
                "event_type": event_type,
            }
        )
