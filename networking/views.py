# networking/views.py
from django.http import JsonResponse, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
from .models import Connection
from .utils import get_remaining_connections_today
from accounts.models import User

@login_required
@require_POST
def send_connection_request(request, username):
    target = get_object_or_404(User, username=username)

    # Can only connect to opposite role
    if target.role == request.user.role:
        return HttpResponseForbidden("You can only connect with the other role.")

    remaining = get_remaining_connections_today(request.user)
    if remaining == 0:
        return HttpResponseForbidden("Daily connection limit reached.")

    # Create or get existing request
    conn, created = Connection.objects.get_or_create(
        from_user=request.user,
        to_user=target,
    )

    if not created:
        return JsonResponse({"detail": "Request already exists."}, status=400)

    return JsonResponse(
        {"detail": "Connection request sent.", "remaining": remaining - 1}
    )
