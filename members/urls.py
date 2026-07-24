from django.urls import path
from . import views
from core import views as outro_views

urlpatterns = [
    path("", outro_views.home_view, name="home"),
    path("login/", views.login_view, name="login"),  # ← MUDOU para login_view
    path("register/", views.register_user, name="register"),
    path("logout/", views.logout_user, name="logout"),
    path("bloqueado/", views.conta_bloqueada, name="conta_bloqueada"),  # ← MUDOU
]
