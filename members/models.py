from django.db import models
from django.contrib.auth.models import User
from PIL import Image
import os


class Perfil(models.Model):
    # OneToOneField
    # Liga Uum perfil a um usuário

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil")
    # Permite acessar via user.perfil
    foto = models.ImageField(
        # ImageField -> Django gerencia o upload
        # auto_now=True -> salva data de alteração
        # Relacionamento:
        # 1 user para 1 perfil
        upload_to="perfis/",
        blank=True,
        null=True,
        verbose_name="Foto do Perfil",
    )
    data_atualizacao = models.DateTimeField(
        auto_now=True, verbose_name="Última atualização"
    )

    def __str__(self):
        return f"Perfil de {self.user.username}"

    def salvar_foto(self):
        """Redimensiona a foto para 300x300 e salva"""
        if self.foto:
            try:
                img = Image.open(self.foto.path)
                if img.height > 300 or img.width > 300:
                    output_size = (300, 300)
                    img.thumbnail(output_size)
                    img.save(self.foto.path)
            except Exception as e:
                print(f"Erro ao redimensionar foto: {e}")
