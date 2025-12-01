from django.urls import path, include
# from .views import index, login, register, logout
from .views import discover, profile

urlpatterns = [
    path('discover/', discover),
    path('profile/', profile),
    # path('login/', login),
    # path('register/', register),
    # path('logout/', logout)
]
