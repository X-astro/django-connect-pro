from django.urls import path, include
from .views import index, login, register, logout

urlpatterns = [
    path('', index),
    path('login/', login),
    path('register/', register),
    path('logout/', logout)
]
