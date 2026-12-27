import hashlib
import logging
from io import BytesIO

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from PIL import Image, UnidentifiedImageError
from rest_framework_simplejwt.tokens import RefreshToken, TokenError

from core.models import Booking, Pet
from core.jwt import revoke_access_token
from .models import Perfil

logger = logging.getLogger(__name__)

LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 15 * 60  # 15 minutos


def _get_client_ip(request):
    remote_addr = request.META.get("REMOTE_ADDR", "unknown")
    trusted_proxy_ips = getattr(settings, "TRUSTED_PROXY_IPS", ())
    if remote_addr not in trusted_proxy_ips:
        return remote_addr

    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return remote_addr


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

        if not user_obj.is_active and user_obj.check_password(senha_digitada):
            logger.info("Tentativa de login em conta pendente de ativação: user_id=%s.", user_obj.id)
            request.session["login_error"] = (
                "Sua conta ainda não foi ativada. Confirme seu e-mail pelo link enviado."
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

        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Informe um e-mail válido.")
            return redirect("home")

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "Este e-mail já está cadastrado.")
            return redirect("home")

        base_username = email.split("@")[0] if "@" in email else "user"
        username = base_username
        if User.objects.filter(username=username).exists():
            username = f"{base_username}_{timezone.now().strftime('%Y%m%d%H%M%S')}"

        # Cadastro público nunca promove is_staff/is_superuser e exige confirmação de e-mail.
        with transaction.atomic():
            user = User.objects.create_user(
                username=username,
                email=email,
                password=senha,
                first_name=nome,
                is_active=False,
                is_staff=False,
                is_superuser=False,
            )

            Perfil.objects.get_or_create(user=user)

            uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            activate_path = reverse(
                "confirmar_email",
                kwargs={"uidb64": uidb64, "token": token},
            )
            activate_url = request.build_absolute_uri(activate_path)

            send_mail(
                subject="Confirme seu cadastro na PetMimos",
                message=(
                    f"Olá, {user.first_name or user.username}!\n\n"
                    f"Para ativar sua conta, acesse o link abaixo:\n{activate_url}\n\n"
                    "Se você não solicitou este cadastro, ignore este e-mail."
                ),
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
                recipient_list=[user.email],
                fail_silently=False,
            )

        logger.info("Novo usuário pendente de ativação: user_id=%s.", user.id)
        messages.success(
            request,
            "Conta criada! Enviamos um link de confirmação para o seu e-mail.",
        )
        return redirect("home")

    return redirect("home")


def confirmar_email(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if not user.is_active:
            user.is_active = True
            user.save(update_fields=["is_active"])
        logger.info("E-mail confirmado e conta ativada: user_id=%s.", user.id)
        messages.success(
            request,
            "E-mail confirmado com sucesso! Agora você já pode fazer login.",
        )
        return redirect("home")

    logger.warning("Tentativa de confirmação de e-mail com link inválido ou expirado.")
    messages.error(request, "Link de confirmação inválido ou expirado.")
    return redirect("home")


def logout_user(request):
    refresh_token = request.session.pop("jwt_refresh_token", None)
    access_jti = request.session.pop("jwt_access_jti", None)

    if access_jti:
        revoke_access_token(access_jti)

    if refresh_token:
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            logger.warning("Token JWT inválido encontrado durante o logout.")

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

        if foto.size > 5 * 1024 * 1024:
            messages.error(request, "A imagem deve ter no máximo 5MB.")
            return redirect("perfil")

        perfil, _ = Perfil.objects.get_or_create(user=request.user)

        try:
            with Image.open(foto) as image:
                image.verify()

            foto.seek(0)
            with Image.open(foto) as image:
                image.load()
                image_format = image.format
                if image_format not in {"JPEG", "PNG", "GIF", "WEBP"}:
                    raise ValidationError("Formato de imagem não permitido.")

                output = BytesIO()
                image.convert("RGBA").save(output, format="PNG")
        except (
            UnidentifiedImageError,
            OSError,
            ValueError,
            SyntaxError,
            Image.DecompressionBombError,
            ValidationError,
        ):
            messages.error(
                request,
                "Selecione uma imagem JPEG, PNG, GIF ou WEBP válida.",
            )
            return redirect("perfil")

        sanitized_foto = SimpleUploadedFile(
            "perfil.png",
            output.getvalue(),
            content_type="image/png",
        )

        if perfil.foto:
            perfil.foto.delete(save=False)

        perfil.foto = sanitized_foto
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
