import re
from io import BytesIO

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from members.models import Perfil


@override_settings(
    TRUSTED_PROXY_IPS=[],
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "members-tests-cache",
        }
    }
)
class MembersAuthAndSecurityTests(TestCase):
    def setUp(self):
        cache.clear()
        mail.outbox.clear()
        self.user = User.objects.create_user(
            username="mel",
            email="mel@example.com",
            password="SenhaForte123!",
            first_name="Mel",
        )
        Perfil.objects.get_or_create(user=self.user)

    def test_register_view_cria_perfil_envia_confirmacao_e_nao_promove_admin(self):
        url = reverse("register")

        invalid = self.client.post(
            url,
            {
                "name": "Invalido",
                "email": "nao-e-email",
                "password": "OutraSenha123!",
            },
        )
        self.assertEqual(invalid.status_code, 302)
        self.assertFalse(User.objects.filter(email="nao-e-email").exists())

        dup = self.client.post(
            url,
            {
                "name": "Mel",
                "email": "MEL@example.com",
                "password": "OutraSenha123!",
            },
        )
        self.assertEqual(dup.status_code, 302)
        self.assertEqual(User.objects.filter(email__iexact="mel@example.com").count(), 1)

        ok = self.client.post(
            url,
            {
                "name": "Ana",
                "email": "Ana@example.com",
                "password": "OutraSenha123!",
                "is_staff": "true",
                "is_superuser": "true",
            },
        )
        self.assertEqual(ok.status_code, 302)
        ana = User.objects.get(email="ana@example.com")
        self.assertTrue(Perfil.objects.filter(user=ana).exists())
        self.assertFalse(ana.is_active)
        self.assertFalse(ana.is_staff)
        self.assertFalse(ana.is_superuser)
        self.assertEqual(len(mail.outbox), 1)

        # Não permite login antes de confirmar o e-mail
        login_url = reverse("login")
        blocked_login = self.client.post(
            login_url,
            {"email": "ana@example.com", "password": "OutraSenha123!"},
        )
        self.assertEqual(blocked_login.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertIn("ativada", self.client.session.get("login_error", ""))

        # Extrai link de confirmação do e-mail e ativa a conta
        match = re.search(r"/confirmar-email/[^/\s]+/[^/\s]+/", mail.outbox[0].body)
        self.assertIsNotNone(match)
        confirm_url = match.group(0)

        confirm_resp = self.client.get(confirm_url)
        self.assertEqual(confirm_resp.status_code, 302)
        ana.refresh_from_db()
        self.assertTrue(ana.is_active)

        # Após ativar, login funciona normalmente
        ok_login = self.client.post(
            login_url,
            {"email": "ana@example.com", "password": "OutraSenha123!"},
        )
        self.assertEqual(ok_login.status_code, 302)
        self.assertEqual(self.client.session.get("_auth_user_id"), str(ana.pk))

        # Reuso do token inválido após ativação não gera erro 500
        invalid_confirm = self.client.get(
            reverse("confirmar_email", kwargs={"uidb64": "invalido", "token": "invalido"})
        )
        self.assertEqual(invalid_confirm.status_code, 302)

    def test_login_bloqueia_apos_5_tentativas_usando_cache(self):
        url = reverse("login")

        for _ in range(5):
            resp = self.client.post(
                url,
                {"email": "mel@example.com", "password": "errada"},
            )
            self.assertEqual(resp.status_code, 302)

        blocked = self.client.post(
            url,
            {"email": "mel@example.com", "password": "SenhaForte123!"},
        )
        self.assertEqual(blocked.status_code, 429)

    def test_login_ignora_x_forwarded_for_de_cliente_direto(self):
        url = reverse("login")

        for attempt in range(5):
            resp = self.client.post(
                url,
                {"email": "mel@example.com", "password": "errada"},
                HTTP_X_FORWARDED_FOR=f"10.0.0.{attempt}",
            )
            self.assertEqual(resp.status_code, 302)

        blocked = self.client.post(
            url,
            {"email": "mel@example.com", "password": "SenhaForte123!"},
            HTTP_X_FORWARDED_FOR="10.0.0.99",
        )
        self.assertEqual(blocked.status_code, 429)

    def test_logout_revoga_access_e_refresh_tokens(self):
        self.client.force_login(self.user)
        token_resp = self.client.post(reverse("session_token"))
        self.assertEqual(token_resp.status_code, 200)
        tokens = token_resp.json()

        logout_resp = self.client.post(reverse("logout"))
        self.assertEqual(logout_resp.status_code, 302)

        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        protected_resp = api.get(reverse("api_pet_list"))
        self.assertEqual(protected_resp.status_code, 401)

        refresh_resp = api.post(
            reverse("token_refresh"),
            {"refresh": tokens["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_resp.status_code, 401)

    def test_upload_svg_e_rejeitado_antes_de_salvar(self):
        self.client.force_login(self.user)
        svg = SimpleUploadedFile(
            "perfil.svg",
            b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            content_type="image/svg+xml",
        )

        resp = self.client.post(reverse("atualizar_foto"), {"foto": svg})

        self.assertEqual(resp.status_code, 302)
        perfil = Perfil.objects.get(user=self.user)
        self.assertFalse(perfil.foto)

    def test_upload_png_valido_e_recodificado(self):
        self.client.force_login(self.user)
        image_buffer = BytesIO()
        Image.new("RGB", (10, 10), "red").save(image_buffer, format="PNG")
        png = SimpleUploadedFile(
            "perfil.png",
            image_buffer.getvalue(),
            content_type="image/png",
        )

        resp = self.client.post(reverse("atualizar_foto"), {"foto": png})

        self.assertEqual(resp.status_code, 302)
        perfil = Perfil.objects.get(user=self.user)
        self.assertTrue(perfil.foto)
        self.assertTrue(perfil.foto.name.endswith(".png"))

    def test_editar_perfil_renderiza_contexto_e_bloqueia_email_duplicado(self):
        User.objects.create_user(
            username="joao",
            email="joao@example.com",
            password="SenhaForte123!",
        )
        self.client.force_login(self.user)
        url = reverse("editar_perfil")

        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, "mel@example.com")

        dup_resp = self.client.post(
            url,
            {"primeiro_nome": "Mel", "email": "JOAO@example.com"},
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "mel@example.com")
