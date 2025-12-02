from django.shortcuts import render, redirect
from allauth.account.views import LoginView, SignupView, LogoutView


def index(request):
    return render(request, template_name="dashboard/index.html")


class AuthLoginView(LoginView):
    template_name = "auth/login.html"


class AuthSignupView(SignupView):
    template_name = "auth/signup.html"


class AuthLogoutView(LogoutView):
    def get(self, *args, **kwargs):
        """Use GET for simple nav logout links."""
        return self.post(*args, **kwargs)
