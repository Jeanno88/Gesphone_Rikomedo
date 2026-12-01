from django.urls import path
from .views import UserLoginView, UserLogoutView, user_list, user_create, user_edit, user_status, user_password_reset

from .role_views import role_list

app_name = "accounts"
urlpatterns = [
    path("roles/", role_list, name="role_list"),
    path("login/", UserLoginView.as_view(), name="login"),
    path("logout/", UserLogoutView.as_view(), name="logout"),
    path("users/new/", user_create, name="user_create"),
    path("users/<int:pk>/edit/", user_edit, name="user_edit"),
    path("users/<int:pk>/status/<str:action>/", user_status, name="user_status"),
    path("users/<int:pk>/password/", user_password_reset, name="user_password_reset"),
    path("users/", user_list, name="user_list"),
]
