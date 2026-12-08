from django.urls import path

from .views import (
    register,
    login,
    current_user,
    refresh_access_token,
)

urlpatterns = [
    path("register/", register, name="register"),
    path("login/", login, name="login"),
    path("token/refresh/", refresh_access_token, name="token-refresh"),
    path("me/", current_user, name="current_user"),
]