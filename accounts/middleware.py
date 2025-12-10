from django.shortcuts import redirect
from django.urls import reverse


class RequireRoleMiddleware:
    """
    Force logged-in users to choose a role (client/developer) if they don't have one.
    This is mainly for social logins where role isn't collected during signup.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        needs_role = (
            request.user.is_authenticated
            and not request.user.role
            and hasattr(request.user, "socialaccount_set")
            and request.user.socialaccount_set.exists()
        )

        if needs_role:
            select_role_url = reverse("accounts:select_role")
            path = request.path
            allow = (
                path == select_role_url
                or path.startswith("/accounts/logout")
                or path.startswith("/static/")
                or path.startswith("/media/")
                or path.startswith("/admin/")
            )
            if not allow:
                return redirect(select_role_url)

        return self.get_response(request)
