from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Max
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from accounts.models import User
from .models import MessageThread, Message


def _get_or_create_thread(user, other):
    ordered = sorted([user, other], key=lambda u: u.id)
    thread, _ = MessageThread.objects.get_or_create(user1=ordered[0], user2=ordered[1])
    return thread


class InboxView(LoginRequiredMixin, View):
    """Inbox landing; selects an active thread and renders HTML."""

    def get(self, request):
        user = request.user
        threads = (
            MessageThread.objects.filter(Q(user1=user) | Q(user2=user))
            .annotate(last_time=Max("message__timestamp"))
            .order_by("-last_time", "-created_at")
            .select_related("user1", "user2")
        )

        active_thread = None
        raw_thread = request.GET.get("thread", "")
        raw_user = request.GET.get("user", "")

        thread_id = raw_thread.split("?")[0] if raw_thread else None
        start_user = raw_user.split("?")[0] if raw_user else None

        if start_user:
            try:
                other = User.objects.get(username=start_user)
                active_thread = _get_or_create_thread(user, other)
            except User.DoesNotExist:
                active_thread = None
        elif thread_id:
            try:
                active_thread = threads.get(id=thread_id)
            except MessageThread.DoesNotExist:
                active_thread = None
        elif threads.exists():
            active_thread = threads.first()

        messages = (
            Message.objects.filter(thread=active_thread)
            .select_related("sender")
            .order_by("timestamp")
            if active_thread
            else []
        )
        messages_payload = [
            {
                "id": m.id,
                "content": m.content,
                "sender": m.sender.username,
                "is_self": m.sender_id == user.id,
                "timestamp": m.timestamp.isoformat(),
            }
            for m in messages
        ]

        thread_details = []
        for thread in threads:
            other = thread.user1 if thread.user1 != user else thread.user2
            last_message = (
                Message.objects.filter(thread=thread).order_by("-timestamp").first()
            )
            thread_details.append(
                {"thread": thread, "other": other, "last_message": last_message}
            )

        context = {
            "threads": threads,
            "thread_details": thread_details,
            "active_thread": active_thread,
            "messages": messages,
            "messages_payload": messages_payload,
            "other_user": (
                active_thread.user1 if active_thread and active_thread.user1 != user else active_thread.user2
            )
            if active_thread
            else None,
        }
        return render(request, "messaging/inbox.html", context)


class SendMessageView(LoginRequiredMixin, View):
    """Handle posting a new message to a thread."""

    def post(self, request, thread_id):
        thread = get_object_or_404(
            MessageThread, Q(user1=request.user) | Q(user2=request.user), id=thread_id
        )
        content = request.POST.get("message", "").strip()
        if not content:
            return HttpResponseBadRequest("Message is required")
        msg = Message.objects.create(thread=thread, sender=request.user, content=content)
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse(
                {
                    "id": msg.id,
                    "content": msg.content,
                    "sender": msg.sender.username,
                    "is_self": True,
                    "timestamp": msg.timestamp.isoformat(),
                }
            )
        return redirect(f"{request.META.get('HTTP_REFERER', '/networking/message/')}?thread={thread.id}")


class ThreadMessagesView(LoginRequiredMixin, View):
    """Return JSON payload of messages in a thread."""

    def get(self, request, thread_id):
        thread = get_object_or_404(
            MessageThread, Q(user1=request.user) | Q(user2=request.user), id=thread_id
        )
        msgs = (
            Message.objects.filter(thread=thread)
            .select_related("sender")
            .order_by("timestamp")
        )
        data = [
            {
                "id": m.id,
                "content": m.content,
                "sender": m.sender.username,
                "is_self": m.sender_id == request.user.id,
                "timestamp": m.timestamp.isoformat(),
            }
            for m in msgs
        ]
        return JsonResponse({"messages": data})
