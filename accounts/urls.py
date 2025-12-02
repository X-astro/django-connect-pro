from django.urls import path
from .views import index, AuthLoginView, AuthSignupView, AuthLogoutView

app_name = "accounts"

urlpatterns = [
    path("", index, name="index"),
    path("login/", AuthLoginView.as_view(), name="login"),
    path("signup/", AuthSignupView.as_view(), name="signup"),
    path("logout/", AuthLogoutView.as_view(), name="logout"),
]
