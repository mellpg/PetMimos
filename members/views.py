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


from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from .models import Perfil
from core.models import Pet, Booking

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

        if tentativas.get(login_input, 0) >= 5:
            return render(request, "lockout.html")

        user_obj = User.objects.filter(email=login_input).first()
        username_final = user_obj.username if user_obj else login_input

        user = authenticate(request, username=username_final, password=senha_digitada)

        if user is not None:
            login(request, user)
            tentativas[login_input] = 0

            # Cria o perfil se não existir
            Perfil.objects.get_or_create(user=user)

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

        # Cria o perfil automaticamente
        Perfil.objects.get_or_create(user=user)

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


# ============================================================
# ════════════════════════════════════════════════════════════════
# NOVAS VIEWS DO PERFIL
# ════════════════════════════════════════════════════════════════
# ============================================================


# ============================================================
# VIEW: PERFIL DO USUÁRIO (COMPLETO)
# ============================================================
@login_required
def perfil_usuario(request):
    """
    Página de perfil do usuário com todos os dados e estatísticas
    """
    # Busca ou cria o perfil do usuário
    perfil, created = Perfil.objects.get_or_create(user=request.user)

    # Estatísticas
    total_agendamentos = Booking.objects.filter(user=request.user).count()
    total_pets = Pet.objects.filter(user=request.user).count()
    total_compras = Booking.objects.filter(
        user=request.user, product__isnull=False
    ).count()
    total_servicos = Booking.objects.filter(
        user=request.user, service__isnull=False
    ).count()

    # Lista de pets do usuário
    pets = Pet.objects.filter(user=request.user).order_by("-created_at")

    context = {
        "usuario": request.user,
        "perfil": perfil,
        "total_agendamentos": total_agendamentos,
        "total_pets": total_pets,
        "total_compras": total_compras,
        "total_servicos": total_servicos,
        "pets": pets,
    }
    return render(request, "perfil.html", context)


# ============================================================
# VIEW: ATUALIZAR NOME
# ============================================================
@login_required
def atualizar_nome(request):
    if request.method == "POST":
        novo_nome = request.POST.get("nome", "").strip()

        if not novo_nome:
            messages.error(request, "❌ O nome não pode estar vazio.")
        elif len(novo_nome) < 3:
            messages.error(request, "❌ O nome deve ter pelo menos 3 caracteres.")
        else:
            request.user.first_name = novo_nome
            request.user.save()
            messages.success(
                request, f'✅ Nome atualizado para "{novo_nome}" com sucesso!'
            )

        return redirect("perfil")

    return redirect("perfil")


# ============================================================
# VIEW: ATUALIZAR FOTO DO PERFIL
# ============================================================
@login_required
def atualizar_foto(request):
    if request.method == "POST":
        foto = request.FILES.get("foto")

        if not foto:
            messages.error(request, "❌ Nenhuma imagem foi selecionada.")
            return redirect("perfil")

        # Verifica o tipo do arquivo
        if not foto.content_type.startswith("image/"):
            messages.error(
                request, "❌ O arquivo deve ser uma imagem (JPG, PNG, GIF, etc)."
            )
            return redirect("perfil")

        # Verifica o tamanho (5MB)
        if foto.size > 5 * 1024 * 1024:
            messages.error(request, "❌ A imagem deve ter no máximo 5MB.")
            return redirect("perfil")

        perfil, created = Perfil.objects.get_or_create(user=request.user)

        # Remove foto antiga se existir
        if perfil.foto:
            perfil.foto.delete(save=False)

        perfil.foto = foto
        perfil.save()

        messages.success(request, "✅ Foto do perfil atualizada com sucesso!")
        return redirect("perfil")

    return redirect("perfil")


# ============================================================
# VIEW: ALTERAR SENHA (COM VALIDAÇÃO)
# ============================================================
@login_required
def alterar_senha(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)

        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Mantém o usuário logado
            messages.success(request, "✅ Sua senha foi alterada com sucesso!")
            return redirect("perfil")
        else:
            # Mostra os erros do formulário
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"❌ {error}")

    context = {
        "usuario": request.user,
    }
    return render(request, "alterar_senha.html", context)


from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from .models import Perfil
from core.models import Pet, Booking

# ... suas funções existentes (login_view, register_user, logout_user, conta_bloqueada) ...


# ============================================================
# VIEW: PERFIL DO USUÁRIO (NOVAS FUNÇÕES)
# ============================================================
@login_required
def perfil_usuario(request):
    perfil, created = Perfil.objects.get_or_create(user=request.user)
    total_agendamentos = Booking.objects.filter(user=request.user).count()
    total_pets = Pet.objects.filter(user=request.user).count()
    total_compras = Booking.objects.filter(
        user=request.user, product__isnull=False
    ).count()

    context = {
        "usuario": request.user,
        "perfil": perfil,
        "total_agendamentos": total_agendamentos,
        "total_pets": total_pets,
        "total_compras": total_compras,
    }
    return render(request, "perfil.html", context)


@login_required
def atualizar_nome(request):
    if request.method == "POST":
        novo_nome = request.POST.get("nome", "").strip()
        if novo_nome:
            request.user.first_name = novo_nome
            request.user.save()
            messages.success(request, "✅ Nome atualizado com sucesso!")
        else:
            messages.error(request, "❌ Nome não pode estar vazio.")
        return redirect("perfil")
    return redirect("perfil")


@login_required
def atualizar_foto(request):
    if request.method == "POST":
        foto = request.FILES.get("foto")
        if foto:
            perfil, created = Perfil.objects.get_or_create(user=request.user)
            if perfil.foto:
                perfil.foto.delete(save=False)
            perfil.foto = foto
            perfil.save()
            messages.success(request, "✅ Foto atualizada com sucesso!")
        else:
            messages.error(request, "❌ Nenhuma imagem selecionada.")
        return redirect("perfil")
    return redirect("perfil")


@login_required
def alterar_senha(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "✅ Senha alterada com sucesso!")
            return redirect("perfil")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"❌ {error}")
    return render(request, "alterar_senha.html")


@login_required
def editar_perfil(request):
    """Página para editar todos os dados do perfil"""
    perfil, created = Perfil.objects.get_or_create(user=request.user)

    if request.method == "POST":
        # Atualiza nome
        primeiro_nome = request.POST.get("primeiro_nome")
        if primeiro_nome:
            request.user.first_name = primeiro_nome

        # Atualiza email
        novo_email = request.POST.get("email")
        if novo_email and novo_email != request.user.email:
            if (
                User.objects.filter(email=novo_email)
                .exclude(id=request.user.id)
                .exists()
            ):
                messages.error(request, "❌ Este e-mail já está em uso.")
            else:
                request.user.email = novo_email

        request.user.save()
        messages.success(request, "✅ Perfil atualizado com sucesso!")
        return redirect("perfil")

    context = {
        "usuario": request.user,
        "perfil": perfil,
    }
    return render(request, "editar_perfil.html", context)
