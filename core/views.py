# core/views.py - CORREÇÃO COMPLETA

from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
import json
from datetime import datetime
from django.utils.timezone import make_aware

from .models import Product, Booking, Pet, Service
from .chatbot_logic import get_chatbot_response


# ==========================================
# 1. HOME VIEW - CORRIGIDA
# ==========================================
def home_view(request):
    show_welcome = request.session.pop('show_welcome', False)
    user_name = request.session.pop('user_name', '')
    login_error = request.session.pop('login_error', None)  # 🔥 PEGA O ERRO
    
    if request.user.is_authenticated:
        user_name = user_name or request.user.first_name or request.user.username
    
    context = {
        'show_welcome_modal': show_welcome,
        'user_name': user_name,
        'user_is_authenticated': request.user.is_authenticated,
        'login_error': login_error,  # 🔥 PASSA O ERRO PARA O TEMPLATE
    }
    return render(request, "index.html", context)
# core/views.py - APENAS ESTA VERSÃO DA LOGIN_VIEW

'''def login_view(request):
    print("🔵 ===== LOGIN VIEW DO CORE ===== ")
    print(f"🔵 Método: {request.method}")
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        print(f"🔵 Email: {email}")
        
        try:
            user = User.objects.get(email=email)
            username = user.username
            print(f"🔵 Usuário encontrado: {username}")
        except User.DoesNotExist:
            username = email
            print(f"🔵 Usuário NÃO encontrado, tentando: {username}")
        
        user = authenticate(request, username=username, password=password)
        print(f"🔵 Autenticação: {user}")
        
        if user is not None:
            login(request, user)
            print(f"🔵 ✅ LOGIN REALIZADO: {user.username}")
            
            request.session['show_welcome'] = True
            request.session['user_name'] = user.first_name or user.username
            request.session.save()
            
            print(f"🔵 Sessão: {dict(request.session)}")
            
            return redirect('home')
        else:
            print(f"🔵 ❌ Falha na autenticação")
            messages.error(request, '❌ E-mail ou senha inválidos!')
            return redirect('home')
    
    return redirect('home')'''


# ==========================================
# 3. REGISTER VIEW
# ==========================================
def register_view(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, '❌ Este e-mail já está cadastrado!')
            return redirect('home')
        
        username = email.split('@')[0]
        if User.objects.filter(username=username).exists():
            username = f"{username}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=name
        )
        
        login(request, user)
        
        request.session['show_welcome'] = True
        request.session['user_name'] = user.first_name or user.username
        request.session.save()
        
        messages.success(request, f'✅ Conta criada com sucesso! Bem-vindo(a), {name}!')
        return redirect('home')
    
    return redirect('home')


# ==========================================
# 4. OUTRAS VIEWS (CONTATO, PRODUTOS, ETC)
# ==========================================
def contato_view(request):
    return render(request, "contato.html")


def produtos_view(request):
    return render(request, "produtos.html")


def service_view(request):
    context = {
        'user_is_authenticated': request.user.is_authenticated,
        'user_name': request.user.first_name or request.user.username,
        'user_email': request.user.email,
    }
    return render(request, "service.html", context)


def chatbot_view(request):
    return render(request, "chat.html")


# ==========================================
# 5. API - COMPRAR PRODUTO
# ==========================================
@csrf_exempt
@login_required
def comprar_produto(request):
    if request.method != "POST":
        return JsonResponse({"detail": "Método não permitido"}, status=405)

    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "Você precisa estar logado para comprar!"}, status=401
        )

    try:
        body_data = json.loads(request.body.decode("utf-8"))
        nome_produto = body_data.get("product_name", "").strip()
        quantidade = int(body_data.get("quantity", 1))

        if not nome_produto:
            return JsonResponse(
                {"detail": "Nome do produto é obrigatório!"}, status=400
            )

        produto = Product.objects.filter(name__icontains=nome_produto).first()

        if not produto:
            return JsonResponse(
                {"detail": f"Produto '{nome_produto}' não encontrado!"}, status=404
            )

        if produto.stock_quantity <= 0:
            return JsonResponse(
                {"detail": f"Produto '{produto.name}' está esgotado!"}, status=400
            )

        if produto.stock_quantity < quantidade:
            return JsonResponse(
                {
                    "detail": f"Estoque insuficiente! Disponível: {produto.stock_quantity} unidades"
                },
                status=400,
            )

        booking = Booking.objects.create(
            user=request.user,
            product=produto,
            date=make_aware(datetime.now()),
            service=None,
            pet=None,
        )

        produto.stock_quantity -= quantidade
        produto.save()

        return JsonResponse(
            {
                "success": True,
                "message": f"✅ Compra de '{produto.name}' realizada com sucesso!",
                "produto": produto.name,
                "quantidade_comprada": quantidade,
                "estoque_restante": produto.stock_quantity,
                "booking_id": booking.id,
                "data_compra": booking.date.strftime("%d/%m/%Y %H:%M"),
            },
            status=200,
        )

    except json.JSONDecodeError:
        return JsonResponse({"detail": "JSON inválido."}, status=400)
    except Exception as e:
        print(f"❌ Erro na compra: {e}")
        return JsonResponse({"detail": f"Erro interno: {str(e)}"}, status=500)


# ==========================================
# 6. API - CHATBOT
# ==========================================
@csrf_exempt
@require_http_methods(["POST"])
def chatbot_api(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        user_message = data.get("message", "").strip()
        conversation_history = data.get("history", [])

        if not user_message:
            return JsonResponse(
                {
                    "error": "Mensagem vazia",
                    "response": "🐾 Por favor, digite uma mensagem para eu poder ajudar! 😊",
                },
                status=400,
            )

        response = get_chatbot_response(user_message, conversation_history)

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
    except Exception as e:
        print(f"❌ Erro no chatbot: {e}")
        return JsonResponse(
            {
                "error": str(e),
                "response": "🐾 Estou com um pequeno problema técnico. Pode tentar novamente. ❤️",
            },
            status=500,
        )


# ==========================================
# 7. CONFIRMAR AGENDAMENTO
# ==========================================
@csrf_exempt
@login_required
@require_http_methods(["POST"])
def confirmar_agendamento(request):
    print("🔵 ===== CONFIRMAR AGENDAMENTO ===== ")
    print(f"🔵 Usuário: {request.user}")

    try:
        data = json.loads(request.body.decode("utf-8"))
        print(f"🔵 Dados recebidos: {data}")

        servico = data.get("servico", "banho")
        pet_nome = data.get("pet_nome", "Pet")
        data_agendamento = data.get("data", datetime.now().strftime("%d/%m/%Y"))
        hora = data.get("hora", "14:00")
        porte = data.get("porte", "Médio")

        print(f"🔵 Salvando: {pet_nome} - {servico} - {data_agendamento} - {hora}")

        pet, created = Pet.objects.get_or_create(
            name=pet_nome, user=request.user, defaults={"species": "Não especificado"}
        )
        print(f"🔵 Pet: {pet.name} (criado: {created})")

        service_map = {
            "banho": "Banho & Tosa",
            "consulta": "Atendimento Veterinário",
            "hotel": "Hotel & Creche",
        }
        service_name = service_map.get(servico, "Banho & Tosa")

        service, created = Service.objects.get_or_create(
            name=service_name, defaults={"price": calcular_preco(servico, porte)}
        )
        print(f"🔵 Serviço: {service.name} (criado: {created})")

        try:
            if "/" in data_agendamento:
                data_obj = datetime.strptime(data_agendamento, "%d/%m/%Y")
            else:
                data_obj = datetime.strptime(data_agendamento, "%Y-%m-%d")
        except:
            data_obj = datetime.now()

        try:
            if ":" in hora:
                hora_obj = datetime.strptime(hora, "%H:%M")
            else:
                hora_obj = datetime.strptime(hora.replace("h", ""), "%H")
            data_obj = data_obj.replace(hour=hora_obj.hour, minute=hora_obj.minute)
        except:
            pass

        data_obj = make_aware(data_obj)

        booking = Booking.objects.create(
            user=request.user,
            pet=pet,
            service=service,
            product=None,
            date=data_obj,
        )
        print(f"✅ Agendamento #{booking.id} criado com sucesso!")

        return JsonResponse(
            {
                "success": True,
                "message": f"""
✅ Agendamento confirmado com sucesso! 🎉

📋 Resumo do agendamento #{booking.id}
• 🐾 Pet: {pet.name}
• 📅 Data: {data_agendamento} às {hora}
• 🏷️ Serviço: {service_name}
• 📏 Porte: {porte}
• 👤 Cliente: {request.user.first_name or request.user.username}

📞 Entraremos em contato para confirmar os detalhes!

Obrigado por confiar na PetMimos! 🐾❤️
""",
                "booking_id": booking.id,
            }
        )

    except Exception as e:
        print(f"❌ Erro ao salvar agendamento: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse(
            {
                "success": False,
                "message": f"⚠️ Erro ao salvar: {str(e)}\n\nTente novamente. 🐾",
            }
        )


def calcular_preco(servico, porte):
    precos = {
        "banho": {"Pequeno": 45, "Médio": 60, "Grande": 80},
        "consulta": 120,
        "hotel": {"Pequeno": 80, "Médio": 100, "Grande": 130},
    }

    if servico in ["banho", "hotel"]:
        return precos[servico].get(porte, 60)
    return precos.get(servico, 120)


# ==========================================
# 8. LISTAR PRODUTOS (API)
# ==========================================
def listar_produtos(request):
    produtos = Product.objects.all().values("id", "name", "price", "stock_quantity")
    return JsonResponse(list(produtos), safe=False)


# ==========================================
# 9. LIMPAR SESSÃO DO WELCOME MODAL
# ==========================================
@csrf_exempt
@require_http_methods(["POST"])
def clear_welcome_session(request):
    if request.session.get('show_welcome'):
        del request.session['show_welcome']
        del request.session['user_name']
    return JsonResponse({'status': 'ok'})