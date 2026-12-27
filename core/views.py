from datetime import datetime
from decimal import Decimal
import json
import logging

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.timezone import make_aware
from django.views.decorators.http import require_http_methods

from .chatbot_logic import get_chatbot_response
from .models import Booking, Pet, Product, Service

logger = logging.getLogger(__name__)

SERVICE_MAP = {
    "banho": ("banho_tosa", "Banho & Tosa"),
    "consulta": ("veterinaria", "Atendimento Veterinário"),
    "hotel": ("hotel_creche", "Hotel & Creche"),
}


def calcular_preco(servico, porte):
    precos = {
        "banho": {
            "Pequeno": Decimal("45.00"),
            "Médio": Decimal("60.00"),
            "Grande": Decimal("80.00"),
        },
        "consulta": Decimal("120.00"),
        "hotel": {
            "Pequeno": Decimal("80.00"),
            "Médio": Decimal("100.00"),
            "Grande": Decimal("130.00"),
        },
    }

    if servico in ("banho", "hotel"):
        return precos[servico].get(porte, Decimal("60.00"))
    return precos.get(servico, Decimal("120.00"))


def home_view(request):
    show_welcome = request.session.pop("show_welcome", False)
    user_name = request.session.pop("user_name", "")
    login_error = request.session.pop("login_error", None)

    if request.user.is_authenticated:
        user_name = user_name or request.user.first_name or request.user.username

    context = {
        "show_welcome_modal": show_welcome,
        "user_name": user_name,
        "user_is_authenticated": request.user.is_authenticated,
        "login_error": login_error,
    }
    return render(request, "index.html", context)


def register_view(request):
    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        email = (request.POST.get("email") or "").strip().lower()
        password = request.POST.get("password") or ""

        if not email or not password:
            messages.error(request, "E-mail e senha são obrigatórios.")
            return redirect("home")

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "Este e-mail já está cadastrado!")
            return redirect("home")

        base_username = email.split("@")[0] or "user"
        username = base_username
        if User.objects.filter(username=username).exists():
            username = f"{base_username}_{timezone.now().strftime('%Y%m%d%H%M%S')}"

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=name,
            is_staff=False,
            is_superuser=False,
        )

        try:
            from members.models import Perfil

            Perfil.objects.get_or_create(user=user)
        except Exception:
            logger.exception("Falha ao criar Perfil automaticamente para user_id=%s", user.id)

        login(request, user)

        request.session["show_welcome"] = True
        request.session["user_name"] = user.first_name or user.username
        request.session.save()

        messages.success(
            request,
            f"Conta criada com sucesso! Bem-vindo(a), {name or user.username}!",
        )
        return redirect("home")

    return redirect("home")


def contato_view(request):
    return render(request, "contato.html")


def produtos_view(request):
    products = Product.objects.filter(is_active=True)
    paginator = Paginator(products, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "user_is_authenticated": request.user.is_authenticated,
        "user_name": request.user.first_name or request.user.username if request.user.is_authenticated else "",
        "products": page_obj.object_list,
        "page_obj": page_obj,
    }
    return render(request, "produtos.html", context)


def service_view(request):
    context = {
        "user_is_authenticated": request.user.is_authenticated,
        "user_name": request.user.first_name or request.user.username if request.user.is_authenticated else "",
        "user_email": request.user.email if request.user.is_authenticated else "",
    }
    return render(request, "service.html", context)


def chatbot_view(request):
    context = {
        "user_is_authenticated": request.user.is_authenticated,
        "user_name": request.user.first_name or request.user.username if request.user.is_authenticated else "",
    }
    return render(request, "chat.html", context)


@login_required
@require_http_methods(["POST"])
def comprar_produto(request, produto_id=None):
    try:
        body_data = json.loads(request.body.decode("utf-8")) if request.body else {}
        nome_produto = (body_data.get("product_name") or "").strip()
        quantidade = int(body_data.get("quantity", 1))

        if not produto_id and not nome_produto:
            return JsonResponse(
                {"detail": "Nome ou ID do produto é obrigatório!"}, status=400
            )
        if quantidade <= 0:
            return JsonResponse(
                {"detail": "Quantidade deve ser maior que zero!"}, status=400
            )

        with transaction.atomic():
            qs = Product.objects.select_for_update()
            if produto_id:
                produto = qs.filter(pk=produto_id).first()
            else:
                produto = qs.filter(name__icontains=nome_produto).first()

            if not produto:
                return JsonResponse(
                    {"detail": "Produto não encontrado!"},
                    status=404,
                )

            if produto.stock_quantity <= 0:
                return JsonResponse(
                    {"detail": f"Produto '{produto.name}' está esgotado!"},
                    status=400,
                )

            if produto.stock_quantity < quantidade:
                return JsonResponse(
                    {
                        "detail": (
                            f"Estoque insuficiente! Disponível: "
                            f"{produto.stock_quantity} unidades"
                        )
                    },
                    status=400,
                )

            total_price = produto.price * Decimal(quantidade)
            produto.stock_quantity -= quantidade
            produto.save(update_fields=["stock_quantity"])

            booking = Booking.objects.create(
                      user=request.user,
                      product=produto,
                      service=None,
                      pet=None,
                      quantity=quantidade,
                      total_price=total_price,
                      date=timezone.now(),
                )

        return JsonResponse(
            {
                "success": True,
                "message": f"Compra de '{produto.name}' realizada com sucesso!",
                "produto": produto.name,
                "quantidade_comprada": quantidade,
                "valor_total": str(total_price),
                "estoque_restante": produto.stock_quantity,
                "booking_id": booking.id,
                "data_compra": timezone.localtime(booking.date).strftime(
                    "%d/%m/%Y %H:%M"
                ),
            },
            status=200,
        )

    except (json.JSONDecodeError, ValueError, TypeError):
        return JsonResponse({"detail": "JSON ou dados inválidos."}, status=400)
    except Exception:
        logger.exception("Erro na compra para user_id=%s", request.user.id)
        return JsonResponse(
            {"detail": "Erro interno ao processar a compra."}, status=500
        )


@require_http_methods(["POST"])
def chatbot_api(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        user_message = (data.get("message") or "").strip()
        conversation_history = data.get("history", [])

        if not isinstance(conversation_history, list):
            conversation_history = []

        if not user_message:
            return JsonResponse(
                {
                    "error": "Mensagem vazia",
                    "response": "🐾 Por favor, digite uma mensagem para eu poder ajudar! 😊",
                },
                status=400,
            )

        response = get_chatbot_response(
            user_message,
            conversation_history,
            user=request.user if request.user.is_authenticated else None,
        )

        return JsonResponse(
            {
                "success": True,
                "response": response,
                "history": conversation_history
                + [
                    {"role": "user", "content": user_message},
                    {"role": "assistant", "content": response},
                ],
            }
        )

    except json.JSONDecodeError:
        return JsonResponse(
            {
                "error": "JSON inválido",
                "response": "🐾 Desculpe, não entendi o formato da sua mensagem.",
            },
            status=400,
        )
    except Exception:
        logger.exception("Erro no chatbot_api")
        return JsonResponse(
            {
                "error": "Erro interno no chatbot.",
                "response": "🐾 Estou com um pequeno problema técnico. Pode tentar novamente. ❤️",
            },
            status=500,
        )


@login_required
@require_http_methods(["POST"])
def confirmar_agendamento(request):
    try:
        data = json.loads(request.body.decode("utf-8"))

        servico = (data.get("servico") or "banho").strip().lower()
        pet_nome = (data.get("pet_nome") or "Pet").strip()
        data_agendamento = str(
            data.get("data") or timezone.localdate().strftime("%d/%m/%Y")
        ).strip()
        hora = str(data.get("hora") or "14:00").strip()
        porte = (data.get("porte") or "Médio").strip().capitalize()

        data_parse = data_agendamento.split(" a ")[0].strip()
        try:
            if "/" in data_parse:
                data_obj = datetime.strptime(data_parse, "%d/%m/%Y")
            else:
                data_obj = datetime.strptime(data_parse, "%Y-%m-%d")
        except ValueError:
            data_obj = datetime.combine(timezone.localdate(), datetime.min.time())

        try:
            if ":" in hora:
                hora_obj = datetime.strptime(hora, "%H:%M")
            else:
                hora_obj = datetime.strptime(hora.lower().replace("h", "").strip(), "%H")
            data_obj = data_obj.replace(hour=hora_obj.hour, minute=hora_obj.minute)
        except ValueError:
            data_obj = data_obj.replace(hour=14, minute=0)

        data_obj = make_aware(data_obj)

        if Booking.objects.filter(
            service__isnull=False,
            date=data_obj,
        ).exists():
            return JsonResponse(
                {
                    "success": False,
                    "message": "Este horário já está reservado. Escolha outro horário.",
                },
                status=409,
            )

        service_code, service_label = SERVICE_MAP.get(
            servico, ("banho_tosa", "Banho & Tosa")
        )
        preco_estimado = calcular_preco(servico, porte)

        with transaction.atomic():
            pet, _ = Pet.objects.get_or_create(
                name=pet_nome,
                user=request.user,
                defaults={"species": "Não especificado"},
            )

            service = Service.objects.filter(name=service_code).first()
            if not service:
                service = Service.objects.create(
                    name=service_code,
                    price=preco_estimado,
                )

            booking = Booking.objects.create(
                user=request.user,
                pet=pet,
                service=service,
                product=None,
                quantity=1,
                total_price=preco_estimado,
                date=data_obj,
            )

        msg = (
            f"✅ Agendamento confirmado com sucesso! 🎉\n\n"
            f"📋 Resumo do agendamento #{booking.id}\n"
            f"• 🐾 Pet: {pet.name}\n"
            f"• 📅 Data: {data_agendamento} às {hora}\n"
            f"• 🏷️ Serviço: {service_label}\n"
            f"• 📏 Porte: {porte}\n"
            f"• 💰 Valor de referência: R$ {preco_estimado}\n"
            f"• 👤 Cliente: {request.user.first_name or request.user.username}\n\n"
            f"📞 Entraremos em contato para confirmar os detalhes!\n\n"
            f"Obrigado por confiar na PetMimos! 🐾❤️"
        )

        return JsonResponse(
            {
                "success": True,
                "message": msg,
                "response": msg,
                "booking_id": booking.id,
            }
        )

    except json.JSONDecodeError:
        return JsonResponse(
            {"success": False, "message": "JSON inválido."}, status=400
        )
    except IntegrityError:
        logger.warning(
            "Conflito de horário ao salvar agendamento para user_id=%s",
            request.user.id,
        )
        return JsonResponse(
            {
                "success": False,
                "message": "Este horário já está reservado. Escolha outro horário.",
            },
            status=409,
        )
    except Exception:
        logger.exception("Erro ao salvar agendamento para user_id=%s", request.user.id)
        return JsonResponse(
            {
                "success": False,
                "message": "Erro ao salvar agendamento. Tente novamente. 🐾",
            },
            status=500,
        )


def listar_produtos(request):
    produtos = list(
        Product.objects.values("id", "name", "price", "stock_quantity")
    )
    return JsonResponse(produtos, safe=False)


@require_http_methods(["POST"])
def clear_welcome_session(request):
    request.session.pop("show_welcome", None)
    request.session.pop("user_name", None)
    return JsonResponse({"status": "ok"})


@require_http_methods(["POST"])
def session_token_view(request):
    """
    Emite par JWT (access/refresh) para um usuário já autenticado via sessão Django.
    Permite ao frontend HTML chamar a API DRF com Authorization: Bearer <access>.
    """
    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "Autenticação necessária."},
            status=401,
        )

    from rest_framework_simplejwt.tokens import RefreshToken

    refresh = RefreshToken.for_user(request.user)
    access = refresh.access_token
    request.session["jwt_refresh_token"] = str(refresh)
    request.session["jwt_access_jti"] = access["jti"]
    request.session.save()
    return JsonResponse(
        {
            "access": str(access),
            "refresh": str(refresh),
            "user": {
                "id": request.user.id,
                "username": request.user.username,
                "name": request.user.first_name or request.user.username,
            },
        }
    )