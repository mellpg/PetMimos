from django.db import models
from django.contrib.auth.models import User


class Product(models.Model):
    name = models.CharField(max_length=200, verbose_name="Produto")
    price = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Preço (R$)"
    )
    stock_quantity = models.PositiveIntegerField(
        default=10, verbose_name="Quantidade em Estoque"
    )

    def __str__(self):
        return f"{self.name} - R$ {self.price}"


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