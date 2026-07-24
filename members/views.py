from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages

# ============================================================
# DICIONÁRIO PARA CONTAR TENTATIVAS (EM MEMÓRIA)
# ============================================================
tentativas = {}


# ============================================================
# VIEW: PÁGINA DE BLOQUEIO
# ============================================================
def conta_bloqueada(request):
    return render(request, "lockout.html")


# ============================================================
# VIEW: LOGIN (COM CONTROLE DE TENTATIVAS)
# ============================================================
def login_view(request):
    if request.method == "POST":
        login_input = request.POST.get("email") or request.POST.get("username")
        senha_digitada = request.POST.get("password")

        # Verifica se o usuário já fez muitas tentativas
        if tentativas.get(login_input, 0) >= 5:
            return render(request, "lockout.html")

        # Permite logar tanto pelo e-mail quanto pelo username
        user_obj = User.objects.filter(email=login_input).first()
        username_final = user_obj.username if user_obj else login_input

        user = authenticate(request, username=username_final, password=senha_digitada)

        if user is not None:
            login(request, user)
            tentativas[login_input] = 0  # Reseta contagem
            messages.success(
                request, f"Bem-vindo(a) de volta, {user.first_name or user.username}!"
            )
            return redirect("home")
        else:
            tentativas[login_input] = tentativas.get(login_input, 0) + 1
            messages.error(request, "E-mail/Usuário ou senha incorretos.")
            return render(request, "index.html")

    return render(request, "index.html")


# ============================================================
# VIEW: CADASTRO DE USUÁRIO
# ============================================================
def register_user(request):
    if request.method == "POST":
        nome = request.POST.get("name", "")
        email = request.POST.get("email", "")
        senha = request.POST.get("password", "")

        if not email or not senha:
            messages.error(request, "E-mail e senha são obrigatórios.")
            return redirect("home")

        username = email.split("@")[0] if email else "user"

        if (
            User.objects.filter(username=username).exists()
            or User.objects.filter(email=email).exists()
        ):
            messages.error(request, "Este e-mail/usuário já está cadastrado.")
            return redirect("home")

        user = User.objects.create_user(username=username, email=email, password=senha)
        user.first_name = nome
        user.save()

        login(request, user)
        messages.success(
            request,
            f"Conta criada com sucesso! Bem-vindo(a), {user.first_name or user.username}!",
        )
        return redirect("home")

    return redirect("home")


# ============================================================
# VIEW: LOGOUT
# ============================================================
def logout_user(request):
    logout(request)
    messages.info(request, "Você saiu da sua conta.")
    return redirect("home")
