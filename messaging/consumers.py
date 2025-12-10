import json

from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.db.models import Q

from .models import MessageThread, Message


class ThreadConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.thread_id = self.scope["url_route"]["kwargs"].get("thread_id")
        self.user = self.scope.get("user")
        self.thread = await self._get_thread()
        if not self.user or not self.user.is_authenticated or not self.thread:
            await self.close()
            return

        self.group_name = f"thread_{self.thread_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data:
            return
        try:
            payload = json.loads(text_data)
        except json.JSONDecodeError:
            return
        content = (payload.get("message") or "").strip()
        if not content or not self.thread:
            return

        message = await self._create_message(content)
        data = {
            "id": message.id,
            "content": message.content,
            "sender": message.sender.username,
            "sender_id": message.sender_id,
            "timestamp": message.timestamp.isoformat(),
        }
        await self.channel_layer.group_send(
            self.group_name, {"type": "chat.message", "message": data}
        )

    async def chat_message(self, event):
        msg = event["message"]
        msg["is_self"] = msg.get("sender_id") == self.user.id
        await self.send(text_data=json.dumps(msg))

    @sync_to_async
    def _get_thread(self):
        try:
            thread = MessageThread.objects.select_related("user1", "user2").get(
                id=self.thread_id
            )
        except MessageThread.DoesNotExist:
            return None
        if thread.user1_id == self.user.id or thread.user2_id == self.user.id:
            return thread
        return None

    @sync_to_async
    def _create_message(self, content):
        return Message.objects.create(
            thread=self.thread, sender=self.user, content=content
        )
