from django.urls import path

from .tokens import LoginView, RefreshView
from .security_views import logout, forgot_password, reset_password, social_login

from .views import RegisterView, CurrentUserView


urlpatterns = [
    path("logout/", logout),
    path("forgot-password/", forgot_password),
    path("reset-password/", reset_password),
    path("social/<str:provider>/", social_login),
    path(
        "register/",
        RegisterView.as_view(),
        name="register",
    ),

    path(
        "login/",
        LoginView.as_view(),
        name="login",
    ),

    path(
        "refresh/",
        RefreshView.as_view(),
        name="token_refresh",
    ),

    path(
        "me/",
        CurrentUserView.as_view(),
        name="current_user",
    ),
]
