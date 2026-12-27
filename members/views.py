import hashlib
import logging

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.utils import timezone

from core.models import Booking, Pet
from .models import Perfil

logger = logging.getLogger(__name__)

LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 15 * 60  # 15 minutos


def _get_client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def _login_cache_key(request, login_input):
    raw = f"{_get_client_ip(request)}:{(login_input or '').strip().lower()}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"login_attempts:{digest}"


def _increment_attempts(cache_key):
    try:
        attempts = cache.get(cache_key, 0) + 1
        cache.set(cache_key, attempts, timeout=LOGIN_LOCKOUT_SECONDS)
        return attempts
    except Exception:
        logger.exception("Falha ao atualizar contador de tentativas no cache.")
        return 0


def _get_attempts(cache_key):
    try:
        return int(cache.get(cache_key, 0) or 0)
    except Exception:
        logger.exception("Falha ao consultar contador de tentativas no cache.")
        return 0


def _reset_attempts(cache_key):
    try:
        cache.delete(cache_key)
    except Exception:
        logger.exception("Falha ao limpar contador de tentativas no cache.")


def login_view(request):
    if request.method == "POST":
        login_input = (
            request.POST.get("email") or request.POST.get("username") or ""
        ).strip()
        senha_digitada = request.POST.get("password") or ""

        cache_key = _login_cache_key(request, login_input)

        if _get_attempts(cache_key) >= LOGIN_MAX_ATTEMPTS:
            logger.warning("Login bloqueado por excesso de tentativas (ip=%s).", _get_client_ip(request))
            return render(request, "lockout.html", status=429)

        user_obj = User.objects.filter(email__iexact=login_input).first()
        if not user_obj:
            user_obj = User.objects.filter(username__iexact=login_input).first()

        if not user_obj:
            attempts = _increment_attempts(cache_key)
            logger.info("Tentativa de login com usuário inexistente (tentativa=%s).", attempts)
            request.session["login_error"] = (
                "E-mail/usuário ou senha inválidos. Verifique os dados ou faça seu cadastro."
            )
            return redirect("home")

        user = authenticate(request, username=user_obj.username, password=senha_digitada)

        if user is not None:
            login(request, user)
            _reset_attempts(cache_key)
            Perfil.objects.get_or_create(user=user)

            request.session["show_welcome"] = True
            request.session["user_name"] = user.first_name or user.username
            request.session.save()

            logger.info("Login realizado com sucesso para user_id=%s.", user.id)
            messages.success(
                request, f"Bem-vindo(a) de volta, {user.first_name or user.username}!"
            )
            return redirect("home")

        attempts = _increment_attempts(cache_key)
        logger.info("Senha incorreta para user_id=%s (tentativa=%s).", user_obj.id, attempts)
        request.session["login_error"] = "Senha incorreta! Tente novamente."
        return redirect("home")

    return render(request, "index.html")


def register_user(request):
    if request.method == "POST":
        nome = (request.POST.get("name") or "").strip()
        email = (request.POST.get("email") or "").strip().lower()
        senha = request.POST.get("password") or ""

        if not email or not senha:
            messages.error(request, "E-mail e senha são obrigatórios.")
            return redirect("home")

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "Este e-mail já está cadastrado.")
            return redirect("home")

        base_username = email.split("@")[0] if "@" in email else "user"
        username = base_username
        if User.objects.filter(username=username).exists():
            username = f"{base_username}_{timezone.now().strftime('%Y%m%d%H%M%S')}"

        # Cadastro público NUNCA pode promover is_staff ou is_superuser
        user = User.objects.create_user(
            username=username,
            email=email,
            password=senha,
            first_name=nome,
            is_staff=False,
            is_superuser=False,
        )

        Perfil.objects.get_or_create(user=user)

        login(request, user)

        request.session["show_welcome"] = True
        request.session["user_name"] = user.first_name or user.username
        request.session.save()

        logger.info("Novo usuário cadastrado: user_id=%s.", user.id)
        messages.success(
            request,
            f"Conta criada com sucesso! Bem-vindo(a), {user.first_name or user.username}!",
        )
        return redirect("home")

    return redirect("home")


def logout_user(request):
    logout(request)
    messages.info(request, "Você saiu da sua conta.")
    return redirect("home")


def conta_bloqueada(request):
    return render(request, "lockout.html")


@login_required
def perfil_usuario(request):
    perfil, _ = Perfil.objects.get_or_create(user=request.user)
    total_agendamentos = Booking.objects.filter(user=request.user).count()
    total_pets = Pet.objects.filter(user=request.user).count()
    total_compras = Booking.objects.filter(
        user=request.user, product__isnull=False
    ).count()
    total_servicos = Booking.objects.filter(
        user=request.user, service__isnull=False
    ).count()

    pets = Pet.objects.filter(user=request.user)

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


@login_required
def atualizar_nome(request):
    if request.method == "POST":
        novo_nome = (request.POST.get("nome") or "").strip()

        if not novo_nome:
            messages.error(request, "O nome não pode estar vazio.")
        elif len(novo_nome) < 3:
            messages.error(request, "O nome deve ter pelo menos 3 caracteres.")
        else:
            request.user.first_name = novo_nome
            request.user.save(update_fields=["first_name"])
            messages.success(
                request, f'Nome atualizado para "{novo_nome}" com sucesso!'
            )

    return redirect("perfil")


@login_required
def atualizar_foto(request):
    if request.method == "POST":
        foto = request.FILES.get("foto")

        if not foto:
            messages.error(request, "Nenhuma imagem foi selecionada.")
            return redirect("perfil")

        if not foto.content_type.startswith("image/"):
            messages.error(
                request, "O arquivo deve ser uma imagem (JPG, PNG, GIF, etc)."
            )
            return redirect("perfil")

        if foto.size > 5 * 1024 * 1024:
            messages.error(request, "A imagem deve ter no máximo 5MB.")
            return redirect("perfil")

        perfil, _ = Perfil.objects.get_or_create(user=request.user)

        if perfil.foto:
            perfil.foto.delete(save=False)

        perfil.foto = foto
        perfil.save()
        perfil.salvar_foto()

        messages.success(request, "Foto do perfil atualizada com sucesso!")

    return redirect("perfil")


@login_required
def alterar_senha(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)

        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Sua senha foi alterada com sucesso!")
            return redirect("perfil")

        for _, errors in form.errors.items():
            for error in errors:
                messages.error(request, error)

    return render(request, "alterar_senha.html")


@login_required
def editar_perfil(request):
    perfil, _ = Perfil.objects.get_or_create(user=request.user)

    if request.method == "POST":
        primeiro_nome = (request.POST.get("primeiro_nome") or "").strip()
        if primeiro_nome:
            request.user.first_name = primeiro_nome

        novo_email = (request.POST.get("email") or "").strip().lower()
        if novo_email and novo_email != (request.user.email or "").lower():
            if (
                User.objects.filter(email__iexact=novo_email)
                .exclude(id=request.user.id)
                .exists()
            ):
                messages.error(request, "Este e-mail já está em uso.")
                return render(
                    request,
                    "editar_perfil.html",
                    {"usuario": request.user, "perfil": perfil},
                )
            request.user.email = novo_email

        request.user.save()
        messages.success(request, "Perfil atualizado com sucesso!")
        return redirect("perfil")

    context = {
        "usuario": request.user,
        "perfil": perfil,
    }
    return render(request, "editar_perfil.html", context)
