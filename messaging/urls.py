from django.urls import path

from .views import InboxView, SendMessageView, ThreadMessagesView

app_name = "messaging"

urlpatterns = [
    path("", InboxView.as_view(), name="inbox"),
    path("thread/<int:thread_id>/send/", SendMessageView.as_view(), name="send_message"),
    path("thread/<int:thread_id>/messages/", ThreadMessagesView.as_view(), name="thread_messages"),
]
