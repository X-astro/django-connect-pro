import json

from django.http import JsonResponse, HttpResponseForbidden, HttpResponseBadRequest
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, render, redirect
from django.db.models import Q, F
from django.utils.http import url_has_allowed_host_and_scheme

from accounts.models import User, Profile
from messaging.models import MessageThread, Message
from .models import Connection, ConnectionNotification
from .utils import get_remaining_connections_today, get_daily_limit
from .tasks import notify_connection_request


def normalize_experience(raw):
    """Convert stored experience data to a predictable list of dicts."""
    normalized = []
    if not raw:
        return normalized
    for item in raw:
        if isinstance(item, dict):
            title = item.get("title", "")
            if not title:
                title = item.get("role", "")
            normalized.append(
                {
                    "title": str(title or ""),
                    "company": str(item.get("company", "") or ""),
                    "duration": str(item.get("duration", "") or ""),
                    "description": str(item.get("description", "") or ""),
                }
            )
        else:
            normalized.append(
                {"title": str(item), "company": "", "duration": "", "description": ""}
            )
    return normalized


@login_required
@require_POST
def send_connection_request(request, username):
    target = get_object_or_404(User, username=username)
    wants_json = request.headers.get("x-requested-with") == "XMLHttpRequest"

    if target.role == request.user.role:
        return (
            HttpResponseForbidden("You can only connect with the other role.")
            if wants_json
            else redirect("networking:discover")
        )

    remaining = get_remaining_connections_today(request.user)
    if remaining == 0:
        return (
            HttpResponseForbidden("Daily connection limit reached.")
            if wants_json
            else redirect("networking:discover")
        )

    conn, created = Connection.objects.get_or_create(
        from_user=request.user,
        to_user=target,
    )

    if not created:
        if wants_json:
            return JsonResponse({"detail": "Request already exists."}, status=400)
        return redirect("networking:discover")

    try:
        notify_connection_request.delay(conn.id, request.user.id, target.id)
    except Exception:
        notify_connection_request(conn.id, request.user.id, target.id)

    updated_remaining = get_remaining_connections_today(request.user)
    if wants_json:
        return JsonResponse(
            {"detail": "Connection request sent.", "remaining": updated_remaining}
        )
    return redirect("networking:discover")


@login_required
def discover(request):
    user = request.user
    opposite_role = 'developer' if user.role == 'client' else 'client'

    query = request.GET.get("q", "").strip()
    if query:
        users_qs = User.objects.filter(role=opposite_role).exclude(id=user.id).filter(
            Q(username__icontains=query)
            | Q(profile__headline__icontains=query)
            | Q(profile__location__icontains=query)
        )
    else:
        users_qs = User.objects.filter(role=opposite_role).exclude(id=user.id)

    users = list(users_qs.select_related("profile"))
    Profile.objects.get_or_create(user=user)
    for person in users:
        if not hasattr(person, "profile"):
            Profile.objects.get_or_create(user=person)

    user_ids = [u.id for u in users]
    connections = Connection.objects.filter(
        Q(from_user=user, to_user__in=user_ids) | Q(to_user=user, from_user__in=user_ids)
    ).select_related("from_user", "to_user")
    conn_map = {}
    for conn in connections:
        other = conn.to_user if conn.from_user == user else conn.from_user
        conn_map[other.id] = {
            "obj": conn,
            "direction": "sent" if conn.from_user == user else "received",
        }
    for person in users:
        if person.id in conn_map:
            person.existing_connection = conn_map[person.id]["obj"]
            person.connection_direction = conn_map[person.id]["direction"]
        else:
            person.existing_connection = None
            person.connection_direction = None

    remaining = get_remaining_connections_today(user)
    limit = get_daily_limit(user)
    active_connections = Connection.objects.filter(status="accepted").filter(
        Q(from_user=user) | Q(to_user=user)
    )

    context = {
        'users': users,
        'remaining': remaining,
        'limit': limit,
        'active_connections': active_connections,
        'search_query': query,
    }
    return render(request, 'networking/discover.html', context)


@login_required
def connections_list(request):
    """List all accepted connections for the current user."""
    user = request.user
    connections = (
        Connection.objects.filter(status="accepted")
        .filter(Q(from_user=user) | Q(to_user=user))
        .select_related("from_user", "to_user", "from_user__profile", "to_user__profile")
    )

    people = []
    for conn in connections:
        other = conn.to_user if conn.from_user == user else conn.from_user
        people.append(other)

    context = {
        "people": people,
        "user": user,
    }
    return render(request, "networking/connections_list.html", context)


@login_required
def profile(request, pk=None):
    profile_user = request.user
    if pk:
        profile_user = get_object_or_404(User, pk=pk)
    profile_obj, _ = Profile.objects.get_or_create(user=profile_user)

    if pk and request.user != profile_user:
        Profile.objects.filter(pk=profile_obj.pk).update(profile_views=F("profile_views") + 1)
        profile_obj.refresh_from_db(fields=["profile_views"])

    if request.method == "POST":
        return redirect("networking:profile_edit")

    active_connections = Connection.objects.filter(status="accepted").filter(
        Q(from_user=profile_user) | Q(to_user=profile_user)
    )
    pending_connections = Connection.objects.filter(
        status="pending", to_user=profile_user
    ).select_related("from_user", "from_user__profile")
    incoming_notifications = ConnectionNotification.objects.filter(
        user=profile_user, is_read=False
    ).select_related("from_user", "connection", "from_user__profile")

    connection_to_profile = None
    if request.user != profile_user:
        connection_to_profile = (
            Connection.objects.filter(
                Q(from_user=request.user, to_user=profile_user)
                | Q(to_user=request.user, from_user=profile_user)
            )
            .exclude(status="rejected")
            .first()
        )

    incoming_requests_data = []
    seen = set()

    for conn in pending_connections:
        incoming_requests_data.append(
            {
                "connection": conn,
                "from_user": conn.from_user,
                "headline": getattr(conn.from_user.profile, "headline", "") or conn.from_user.get_role_display(),
                "status": conn.status,
                "can_act": True,
            }
        )
        seen.add(conn.id)

    for notif in incoming_notifications:
        conn = notif.connection
        status = conn.status if conn else "pending"
        can_act = bool(conn and conn.status == "pending" and conn.to_user_id == profile_user.id)
        conn_id = conn.id if conn else None
        if conn_id is None or conn_id not in seen:
            incoming_requests_data.append(
                {
                    "connection": conn,
                    "from_user": notif.from_user,
                    "headline": getattr(notif.from_user.profile, "headline", "") or notif.from_user.get_role_display(),
                    "status": status,
                    "can_act": can_act,
                    "notification": notif,
                }
            )
            if conn_id:
                seen.add(conn_id)

    if incoming_notifications.exists():
        incoming_notifications.update(is_read=True)

    incoming_requests_payload = [
        {
            "from_username": item["from_user"].username,
            "headline": item["headline"],
            "connection_id": item["connection"].id if item["connection"] else None,
            "status": item["status"],
        }
        for item in incoming_requests_data
    ]

    outgoing_requests = Connection.objects.filter(
        status="pending", from_user=profile_user
    ).select_related("to_user")
    remaining = get_remaining_connections_today(profile_user)
    limit = get_daily_limit(profile_user)

    context = {
        "profile_user": profile_user,
        "profile": profile_obj,
        "experience_entries": normalize_experience(profile_obj.experience),
        "active_connections": active_connections,
        "active_count": active_connections.count(),
        "incoming_requests": incoming_requests_data,
        "incoming_requests_payload": incoming_requests_payload,
        "outgoing_requests": outgoing_requests,
        "remaining_connections": remaining,
        "daily_limit": limit,
        "profile_views": profile_obj.profile_views,
        "connection_to_profile": connection_to_profile,
    }
    return render(request, 'networking/profile.html', context)


@login_required
def edit_profile(request, pk=None):
    """Render a dedicated profile edit page for the current user."""
    profile_user = request.user
    if pk and pk != request.user.id:
        return HttpResponseForbidden("You can only edit your own profile.")

    profile_obj, _ = Profile.objects.get_or_create(user=profile_user)

    if request.method == "POST":
        profile_obj.headline = request.POST.get("headline", "").strip()
        profile_obj.location = request.POST.get("location", "").strip()
        profile_obj.bio = request.POST.get("bio", "").strip()
        profile_obj.goals = request.POST.get("goals", "").strip()
        picture = request.FILES.get("profile_picture")
        if picture:
            profile_obj.profile_picture = picture
        skills_raw = request.POST.get("skills", "")
        skills_list = [s.strip() for s in skills_raw.split(",") if s.strip()]
        profile_obj.skills = skills_list
        experience_raw = request.POST.get("experience_json", "[]")
        try:
            experience_data = json.loads(experience_raw)
            if not isinstance(experience_data, list):
                experience_data = []
        except json.JSONDecodeError:
            experience_data = []
        profile_obj.experience = experience_data
        profile_obj.save()
        return redirect("networking:profile")

    active_connections = Connection.objects.filter(status="accepted").filter(
        Q(from_user=profile_user) | Q(to_user=profile_user)
    )
    remaining = get_remaining_connections_today(profile_user)
    limit = get_daily_limit(profile_user)

    context = {
        "profile_user": profile_user,
        "profile": profile_obj,
        "active_count": active_connections.count(),
        "remaining_connections": remaining,
        "daily_limit": limit,
        "profile_views": profile_obj.profile_views,
    }
    return render(request, "networking/profile_edit.html", context)


@login_required
def message(request):
    target = reverse("messaging:inbox")
    user = request.GET.get("user")
    if user:
        target = f"{target}?user={user}"
    return redirect(target)


@login_required
def incoming_requests_feed(request):
    """Return pending incoming requests (pending connections + unread notifications)."""
    pending_conns = (
        Connection.objects.filter(to_user=request.user, status="pending")
        .select_related("from_user", "from_user__profile")
    )
    notifications = (
        ConnectionNotification.objects.filter(user=request.user, is_read=False)
        .select_related("from_user", "connection", "from_user__profile")
    )

    items = {}
    for conn in pending_conns:
        items[conn.id] = {
            "from_username": conn.from_user.username,
            "headline": getattr(conn.from_user.profile, "headline", "") or conn.from_user.get_role_display(),
            "connection_id": conn.id,
            "status": conn.status,
        }

    for n in notifications:
        if n.connection_id is None or n.connection_id in items:
            continue
        if n.connection and n.connection.status == "pending":
            items[n.connection_id] = {
                "from_username": n.from_user.username,
                "headline": getattr(getattr(n.from_user, "profile", None), "headline", "") or n.from_user.get_role_display(),
                "connection_id": n.connection_id,
                "status": n.connection.status,
            }

    data = list(items.values())
    return JsonResponse({"notifications": data, "count": len(data)})


@login_required
def incoming_requests_page(request):
    """Render a page that lists incoming connection requests."""
    user = request.user

    incoming_conns = (
        Connection.objects.filter(to_user=user)
        .select_related("from_user", "from_user__profile")
        .order_by("-created_at")
    )
    notifications = (
        ConnectionNotification.objects.filter(user=user, is_read=False)
        .select_related("from_user", "connection", "from_user__profile")
    )

    items = []
    seen = set()

    for conn in incoming_conns:
        items.append(
            {
                "connection": conn,
                "from_user": conn.from_user,
                "headline": getattr(conn.from_user.profile, "headline", "") or conn.from_user.get_role_display(),
                "status": conn.status,
                "can_act": conn.status == "pending",
                "role": conn.from_user.get_role_display() if conn.from_user.role else "",
            }
        )
        seen.add(conn.id)

    for notif in notifications:
        conn = notif.connection
        if conn and conn.id in seen:
            continue
        if conn and conn.to_user_id != user.id:
            continue
        items.append(
            {
                "connection": conn,
                "from_user": notif.from_user,
                "headline": getattr(getattr(notif.from_user, "profile", None), "headline", "") or notif.from_user.get_role_display(),
                "status": conn.status if conn else "pending",
                "can_act": bool(conn and conn.status == "pending"),
                "role": notif.from_user.get_role_display() if notif.from_user.role else "",
            }
        )
        if conn:
            seen.add(conn.id)

    if notifications.exists():
        notifications.update(is_read=True)

    actionable = [i for i in items if i.get("can_act")]
    others = [i for i in items if not i.get("can_act")]

    return render(
        request,
        "networking/incoming_requests.html",
        {
            "incoming_requests": items,
            "actionable_requests": actionable,
            "other_requests": others,
        },
    )


@login_required
@require_POST
def respond_connection_request(request, pk):
    connection = get_object_or_404(Connection, pk=pk, to_user=request.user)
    action = request.POST.get("action")
    if action not in {"accept", "decline"}:
        return HttpResponseBadRequest("Invalid action")

    connection.status = "accepted" if action == "accept" else "rejected"
    connection.save(update_fields=["status"])

    ConnectionNotification.objects.filter(connection=connection, user=request.user).update(
        is_read=True
    )
    wants_json = request.headers.get("x-requested-with") == "XMLHttpRequest"
    if wants_json:
        return JsonResponse({"status": connection.status})
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = None
    return redirect(next_url or "networking:discover")
