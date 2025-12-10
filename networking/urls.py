from django.urls import path
from .views import (
    discover,
    profile,
    edit_profile,
    connections_list,
    message,
    send_connection_request,
    respond_connection_request,
    incoming_requests_feed,
    incoming_requests_page,
)

app_name = "networking"

urlpatterns = [
    path('discover/', discover, name="discover"),
    path('incoming-requests/', incoming_requests_page, name="incoming_requests"),
    path('connections/', connections_list, name="connections_list"),
    path('profile/', profile, name="profile"),
    path('profile/<int:pk>/', profile, name="profile_detail"),
    path('profile/edit/', edit_profile, name="profile_edit"),
    path('profile/<int:pk>/edit/', edit_profile, name="profile_edit_pk"),
    path('profile/<int:pk>/update/', edit_profile, name="profile_update"),
    path('message/', message, name="messages"),
    path('connect/<str:username>/', send_connection_request, name="connect"),
    path('connect/<int:pk>/respond/', respond_connection_request, name="respond_connection"),
    path('api/incoming-requests/', incoming_requests_feed, name="incoming_requests_feed"),
]
