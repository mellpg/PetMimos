from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from members.models import Perfil


@override_settings(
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
        self.user = User.objects.create_user(
            username="mel",
            email="mel@example.com",
            password="SenhaForte123!",
            first_name="Mel",
        )
        Perfil.objects.get_or_create(user=self.user)

    def test_register_view_cria_perfil_bloqueia_email_duplicado_e_nao_promove_admin(self):
        url = reverse("register")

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
        self.assertFalse(ana.is_staff)
        self.assertFalse(ana.is_superuser)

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
