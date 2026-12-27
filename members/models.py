from django.db import models
from django.contrib.auth.models import User
from PIL import Image, UnidentifiedImageError
import logging

logger = logging.getLogger(__name__)


class Perfil(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil")
    foto = models.ImageField(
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
        """Redimensiona a foto para até 300x300 e salva."""
        if not self.foto:
            return
        try:
            img = Image.open(self.foto.path)
            if img.height > 300 or img.width > 300:
                img.thumbnail((300, 300))
                img.save(self.foto.path)
        except (
            UnidentifiedImageError,
            OSError,
            ValueError,
            SyntaxError,
            Image.DecompressionBombError,
        ) as exc:
            logger.warning("Erro ao redimensionar foto do perfil %s: %s", self.user_id, exc)
            
            
            
