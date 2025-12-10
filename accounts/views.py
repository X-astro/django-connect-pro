from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.generic import TemplateView
from allauth.account.views import LoginView, SignupView, LogoutView

from .models import User


class IndexView(TemplateView):
    template_name = "dashboard/index.html"


class AuthLoginView(LoginView):
    template_name = "auth/login.html"


class AuthSignupView(SignupView):
    template_name = "auth/signup.html"


class AuthLogoutView(LogoutView):
    def get(self, *args, **kwargs):
        """Use GET for simple nav logout links."""
        return self.post(*args, **kwargs)


@method_decorator(login_required, name="dispatch")
class SelectRoleView(TemplateView):
    template_name = "auth/select_role.html"

    def post(self, request, *args, **kwargs):
        choice = request.POST.get("role")
        valid_choices = {c[0] for c in User.ROLE_CHOICES}
        if choice in valid_choices:
            request.user.role = choice
            if not request.user.membership_plan:
                request.user.membership_plan = "free"
            request.user.save(update_fields=["role", "membership_plan"])
            return redirect("networking:profile")
        return self.get(request, *args, **kwargs)
