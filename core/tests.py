import json
from decimal import Decimal
from io import StringIO

from django.contrib.auth.models import User
from django.core.mail import EmailMessage
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from core.chatbot_logic import (
    _extrair_dados_agendamento_local,
    get_chatbot_response,
)
from core.email_backends import DecodedConsoleEmailBackend
from core.models import Booking, Pet, Product, Service
from members.models import Perfil


@override_settings(SECURE_SSL_REDIRECT=False)
class CoreLegacySessionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="mel",
            email="mel@example.com",
            password="SenhaForte123!",
            first_name="Mel",
        )
        Perfil.objects.get_or_create(user=self.user)
        self.product = Product.objects.create(
            name="Racao Premium",
            price=Decimal("50.00"),
            stock_quantity=5,
        )

    def test_comprar_produto_desconta_estoque_e_cria_booking(self):
        self.client.force_login(self.user)
        url = reverse("comprar_produto")

        resp = self.client.post(
            url,
            data=json.dumps({"product_name": "Racao Premium", "quantity": 2}),
            content_type="application/json",
        )

        self.assertEqual(resp.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)

        booking = Booking.objects.get(user=self.user, product=self.product)
        self.assertEqual(booking.quantity, 2)
        self.assertEqual(booking.total_price, Decimal("100.00"))

    def test_extrai_primeiro_servico_e_dados_completos(self):
        dados = _extrair_dados_agendamento_local(
            "Banho, Consulta, Hotel, Zoe, 13/02/2027, 15h. pequeno"
        )

        self.assertEqual(dados["servico"], "banho")
        self.assertEqual(dados["pet_nome"], "Zoe")
        self.assertEqual(dados["data"], "13/02/2027")
        self.assertEqual(dados["hora"], "15:00")
        self.assertEqual(dados["porte"], "Pequeno")

        resposta = get_chatbot_response(
            "Banho, Consulta, Hotel, Zoe, 13/02/2027, 15h. pequeno"
        )
        self.assertIn("Resumo do agendamento: Banho para Zoe", resposta)
        self.assertIn('"servico": "banho"', resposta)
        self.assertNotIn('"servico": "hotel"', resposta)

    def test_comprar_produto_sem_estoque_retorna_400(self):
        self.client.force_login(self.user)
        url = reverse("comprar_produto")

        resp = self.client.post(
            url,
            data=json.dumps({"product_name": "Racao Premium", "quantity": 99}),
            content_type="application/json",
        )

        self.assertEqual(resp.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)

    def test_compra_requer_token_csrf(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)

        response = csrf_client.post(
            reverse("comprar_produto"),
            data=json.dumps({"product_name": "Racao Premium", "quantity": 1}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_pagina_produtos_renderiza_produtos_do_painel(self):
        inactive_product = Product.objects.create(
            name="Produto Inativo",
            price=Decimal("20.00"),
            stock_quantity=3,
            is_active=False,
        )

        response = self.client.get(reverse("pagina_produtos"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)
        self.assertNotContains(response, inactive_product.name)
        self.assertContains(response, f'data-estoque="{self.product.stock_quantity}"')

    def test_pagina_produtos_pagina_produtos_cadastrados(self):
        for index in range(6):
            Product.objects.create(
                name=f"Produto {index}",
                price=Decimal("10.00"),
                stock_quantity=1,
            )

        response = self.client.get(reverse("pagina_produtos"), {"page": 2})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(len(response.context["products"]), 1)
        self.assertContains(response, self.product.name)
        self.assertContains(response, 'href="?page=1"')

    def test_confirmar_agendamento_padroniza_service_name_e_retorna_message(self):
        self.client.force_login(self.user)
        url = reverse("confirmar_agendamento")

        resp = self.client.post(
            url,
            data=json.dumps(
                {
                    "servico": "banho",
                    "pet_nome": "Thor",
                    "data": "20/12/2026",
                    "hora": "14:00",
                    "porte": "Médio",
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertIn("message", payload)
        self.assertIn("response", payload)
        self.assertTrue(Service.objects.filter(name="banho_tosa").exists())
        self.assertTrue(Booking.objects.filter(user=self.user, pet__name="Thor").exists())

    def test_confirmar_agendamento_impede_horario_duplicado_entre_usuarios(self):
        second_user = User.objects.create_user(
            username="ana",
            email="ana@example.com",
            password="SenhaForte123!",
        )
        url = reverse("confirmar_agendamento")
        payload = {
            "servico": "banho",
            "pet_nome": "Thor",
            "data": "20/12/2026",
            "hora": "14:00",
            "porte": "Médio",
        }

        self.client.force_login(self.user)
        first_response = self.client.post(
            url,
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.client.force_login(second_user)
        second_response = self.client.post(
            url,
            data=json.dumps({**payload, "pet_nome": "Luna"}),
            content_type="application/json",
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 409)
        self.assertEqual(
            Booking.objects.filter(service__isnull=False).count(),
            1,
        )

    def test_session_token_requer_sessao_e_emite_jwt(self):
        url = reverse("session_token")

        unauth = self.client.post(url)
        self.assertEqual(unauth.status_code, 401)

        self.client.force_login(self.user)
        auth_resp = self.client.post(url)
        self.assertEqual(auth_resp.status_code, 200)
        data = auth_resp.json()
        self.assertIn("access", data)
        self.assertIn("refresh", data)


@override_settings(SECURE_SSL_REDIRECT=False)
class DecodedConsoleEmailBackendTests(TestCase):
    def test_mostra_link_de_confirmacao_sem_quebra_quoted_printable(self):
        stream = StringIO()
        backend = DecodedConsoleEmailBackend(stream=stream)
        link = (
            "http://127.0.0.1:8000/confirmar-email/"
            "MTk/dk99ju-224b1acae38001eabf9c7c6542d05466/"
        )
        message = EmailMessage(
            subject="Confirme seu cadastro",
            body=f"Olá!\n\nAcesse o link:\n{link}",
            from_email="nao-responda@petmimos.com.br",
            to=["cliente@example.com"],
        )

        backend.send_messages([message])

        output = stream.getvalue()
        self.assertIn(link, output)
        self.assertNotIn("=\n", output)


class CoreJWTAndSecurityAPITests(TestCase):
    def setUp(self):
        self.api = APIClient()
        self.owner = User.objects.create_user(
            username="dono",
            email="dono@example.com",
            password="SenhaForte123!",
        )
        self.other = User.objects.create_user(
            username="outro",
            email="outro@example.com",
            password="SenhaForte123!",
        )
        self.admin = User.objects.create_user(
            username="admin_user",
            email="admin@example.com",
            password="SenhaForte123!",
            is_staff=True,
        )
        self.product = Product.objects.create(
            name="Brinquedo Mordedor",
            price=Decimal("34.90"),
            stock_quantity=5,
        )
        self.service = Service.objects.create(
            name="banho_tosa",
            price=Decimal("60.00"),
        )
        self.owner_pet = Pet.objects.create(
            name="Luna",
            species="Cachorro",
            user=self.owner,
        )
        self.owner_booking = Booking.objects.create(
            user=self.owner,
            pet=self.owner_pet,
            service=self.service,
            quantity=1,
            total_price=Decimal("60.00"),
            date=timezone.now(),
        )

    def _get_tokens(self, username, password="SenhaForte123!"):
        resp = self.api.post(
            reverse("token_obtain_pair"),
            {"username": username, "password": password},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        return resp.data

    def _auth_as(self, username):
        tokens = self._get_tokens(username)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        return tokens

    def test_token_obtain_e_refresh_operacionais(self):
        tokens = self._get_tokens("dono")
        refresh_resp = self.api.post(
            reverse("token_refresh"),
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_resp.status_code, 200)
        self.assertIn("access", refresh_resp.data)

    def test_rotas_protegidas_retornam_401_sem_jwt(self):
        self.assertEqual(
            self.api.post(
                reverse("api_product_buy"),
                {"product_name": "Brinquedo Mordedor", "quantity": 1},
                format="json",
            ).status_code,
            401,
        )
        self.assertEqual(self.api.get(reverse("api_pet_list")).status_code, 401)
        self.assertEqual(self.api.get(reverse("api_booking_list")).status_code, 401)
        self.assertEqual(
            self.api.get(reverse("api_admin_booking_list")).status_code,
            401,
        )

    def test_listagem_publica_produtos_e_servicos(self):
        self.assertEqual(self.api.get(reverse("api_product_list")).status_code, 200)
        self.assertEqual(self.api.get(reverse("api_service_list")).status_code, 200)

    def test_compra_api_desconta_estoque_e_grava_decimal(self):
        self._auth_as("dono")
        resp = self.api.post(
            reverse("api_product_buy"),
            {"product_id": self.product.id, "quantity": 2},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["valor_total"], "69.80")
        self.assertEqual(resp.data["estoque_restante"], 3)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)

        booking = Booking.objects.get(pk=resp.data["booking_id"])
        self.assertEqual(booking.user, self.owner)
        self.assertEqual(booking.quantity, 2)
        self.assertEqual(booking.total_price, Decimal("69.80"))

    def test_compra_api_sem_estoque_retorna_400(self):
        self._auth_as("dono")
        resp = self.api.post(
            reverse("api_product_buy"),
            {"product_id": self.product.id, "quantity": 50},
            format="json",
        )
        self.assertEqual(resp.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)

    def test_anti_idor_pet_retorna_403_para_terceiro_e_permite_dono_e_admin(self):
        detail_url = reverse("api_pet_detail", args=[self.owner_pet.id])

        self._auth_as("outro")
        self.assertEqual(self.api.get(detail_url).status_code, 403)
        self.assertEqual(
            self.api.patch(detail_url, {"name": "Hack"}, format="json").status_code,
            403,
        )
        self.assertEqual(self.api.delete(detail_url).status_code, 403)

        self._auth_as("dono")
        self.assertEqual(self.api.get(detail_url).status_code, 200)

        self._auth_as("admin_user")
        self.assertEqual(self.api.get(detail_url).status_code, 200)

    def test_anti_idor_booking_retorna_403_e_bloqueia_pet_alheio(self):
        detail_url = reverse("api_booking_detail", args=[self.owner_booking.id])

        self._auth_as("outro")
        self.assertEqual(self.api.get(detail_url).status_code, 403)
        self.assertEqual(
            self.api.patch(detail_url, {"quantity": 3}, format="json").status_code,
            403,
        )
        self.assertEqual(self.api.delete(detail_url).status_code, 403)

        # Não pode criar booking usando o pet de outro usuário
        create_resp = self.api.post(
            reverse("api_booking_list"),
            {
                "pet": self.owner_pet.id,
                "service": self.service.id,
                "quantity": 1,
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, 403)

    def test_cancelar_booking_de_produto_restaura_estoque(self):
        self._auth_as("dono")
        buy_resp = self.api.post(
            reverse("api_product_buy"),
            {"product_id": self.product.id, "quantity": 2},
            format="json",
        )
        self.assertEqual(buy_resp.status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)

        cancel_resp = self.api.delete(
            reverse("api_booking_detail", args=[buy_resp.data["booking_id"]])
        )
        self.assertEqual(cancel_resp.status_code, 204)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 5)

    def test_rotas_administrativas_bloqueiam_cliente_comum_com_403(self):
        self._auth_as("dono")
        self.assertEqual(
            self.api.get(reverse("api_admin_booking_list")).status_code, 403
        )
        self.assertEqual(
            self.api.get(reverse("api_admin_product_list")).status_code, 403
        )
        self.assertEqual(
            self.api.post(
                reverse("api_product_list"),
                {"name": "Item Fake", "price": "10.00", "stock_quantity": 1},
                format="json",
            ).status_code,
            403,
        )

        self._auth_as("admin_user")
        self.assertEqual(
            self.api.get(reverse("api_admin_booking_list")).status_code, 200
        )
        self.assertEqual(
            self.api.post(
                reverse("api_admin_product_list"),
                {"name": "Coleira Luxo", "price": "89.90", "stock_quantity": 10},
                format="json",
            ).status_code,
            201,
        )
