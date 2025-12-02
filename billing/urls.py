from django.urls import path
from .views import SubscriptionView, ActivateSubscriptionView

urlpatterns = [
    path("subscription/", SubscriptionView.as_view(), name="subscription"),
    path("api/subscription/activate/", ActivateSubscriptionView.as_view(), name="subscription_activate"),
]
