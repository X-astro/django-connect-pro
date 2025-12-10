from django.urls import path
from .views import IndexView, AuthLoginView, AuthSignupView, AuthLogoutView, SelectRoleView

app_name = "accounts"

urlpatterns = [
    path("", IndexView.as_view(), name="index"),
    path("login/", AuthLoginView.as_view(), name="login"),
    path("signup/", AuthSignupView.as_view(), name="signup"),
    path("logout/", AuthLogoutView.as_view(), name="logout"),
    path("select-role/", SelectRoleView.as_view(), name="select_role"),
]
