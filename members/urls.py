from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("register/", views.register_user, name="register"),
    path("logout/", views.logout_user, name="logout"),
    path("bloqueado/", views.conta_bloqueada, name="conta_bloqueada"),
    path("perfil/", views.perfil_usuario, name="perfil"),
    path("atualizar-nome/", views.atualizar_nome, name="atualizar_nome"),
    path("atualizar-foto/", views.atualizar_foto, name="atualizar_foto"),
    path("alterar-senha/", views.alterar_senha, name="alterar_senha"),
    path("editar-perfil/", views.editar_perfil, name="editar_perfil"),
    path("confirmar-email/<uidb64>/<token>/", views.confirmar_email, name="confirmar_email"),
]
