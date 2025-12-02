from django.urls import path

from .views import inbox, send_message, thread_messages

app_name = "messaging"

urlpatterns = [
    path("", inbox, name="inbox"),
    path("thread/<int:thread_id>/send/", send_message, name="send_message"),
    path("thread/<int:thread_id>/messages/", thread_messages, name="thread_messages"),
]
