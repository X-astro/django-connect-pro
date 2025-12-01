from django.urls import path, include
# from .views import index, login, register, logout
from .views import discover, profile, message

urlpatterns = [
    path('discover/', discover),
    path('profile/', profile),
    path('message/', message),
    # path('login/', login),
    # path('register/', register),
    # path('logout/', logout)
]
