from django.db import models
from django.contrib.auth.models import User


class Product(models.Model):
    CATEGORIA_CHOICES = [
        ('racoes', 'Rações e Petiscos'),
        ('brinquedos', 'Brinquedos'),
        ('acessorios', 'Acessórios e Camas'),
        ('saude', 'Farmácia / Higiene'),
    ]

    ESPECIE_CHOICES = [
        ('todos', 'Todos os pets'),
        ('caes', 'Cachorros'),
        ('gatos', 'Gatos'),
    ]

    name = models.CharField(max_length=200, verbose_name="Produto")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Preço (R$)")
    stock_quantity = models.PositiveIntegerField(default=10, verbose_name="Quantidade em Estoque")

    category = models.CharField(max_length=20, choices=CATEGORIA_CHOICES, default='racoes', verbose_name="Categoria")
    species = models.CharField(max_length=10, choices=ESPECIE_CHOICES, default='todos', verbose_name="Espécie")
    image = models.ImageField(upload_to='products/', blank=True, null=True, verbose_name="Imagem")
    image_url = models.URLField(blank=True, null=True, verbose_name="URL da Imagem (opcional)")
    description = models.TextField(blank=True, verbose_name="Descrição")
    old_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, verbose_name="Preço Antigo (opcional)")
    discount_badge = models.CharField(max_length=20, blank=True, verbose_name="Selo de Desconto")
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=5.0, verbose_name="Avaliação")
    rating_count = models.PositiveIntegerField(default=0, verbose_name="Número de Avaliações")
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Produto"
        verbose_name_plural = "Produtos"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - R$ {self.price}"

    @property
    def imagem_final(self):
        if self.image:
            return self.image.url
        if self.image_url:
            return self.image_url
        return "https://via.placeholder.com/300x300/1e5f8e/fff?text=PetMimos"

    @property
    def tem_desconto(self):
        return self.old_price and self.old_price > self.price

    @property
    def sem_estoque(self):
        return self.stock_quantity <= 0


class Service(models.Model):
    nossos_servicos = [
        ("banho_tosa", "Banho & Tosa"),
        ("veterinaria", "Atendimento Veterinário"),
        ("hotel_creche", "Hotel & Creche"),
    ]

    name = models.CharField(
        max_length=50, choices=nossos_servicos, verbose_name="Serviço"
    )
    price = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Preço (R$)"
    )

    def __str__(self):
        return f"{self.get_name_display()} - R$ {self.price}"


class Pet(models.Model):
    name = models.CharField(max_length=50, verbose_name="Nome do Pet")
    species = models.CharField(max_length=30, verbose_name="Espécie")
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="pets", verbose_name="Dono"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")

    def __str__(self):
        return f"{self.name} ({self.user.username})"


class Booking(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="bookings", verbose_name="Cliente"
    )
    pet = models.ForeignKey(
        Pet, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Pet"
    )
    service = models.ForeignKey(
        Service,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Serviço",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Produto Comprado",
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name="Quantidade")
    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Valor Total (R$)",
    )
    date = models.DateTimeField(verbose_name="Data e Hora")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["date"],
                condition=models.Q(service__isnull=False),
                name="unique_service_booking_datetime",
            )
        ]