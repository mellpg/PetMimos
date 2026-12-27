from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Booking, Pet, Product, Service


class ProductSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.00"),
    )

    class Meta:
        model = Product
        fields = ["id", "name", "price", "stock_quantity"]
        read_only_fields = ["id"]

    def validate_name(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("O nome do produto é obrigatório.")
        return cleaned


class ServiceSerializer(serializers.ModelSerializer):
    name_display = serializers.CharField(source="get_name_display", read_only=True)
    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = Service
        fields = ["id", "name", "name_display", "price"]
        read_only_fields = ["id", "name", "name_display", "price"]


class CompraProdutoSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=False, min_value=1)
    product_name = serializers.CharField(
        required=False,
        allow_blank=False,
        max_length=200,
    )
    quantity = serializers.IntegerField(default=1, min_value=1)

    def validate_product_name(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("O nome do produto não pode estar vazio.")
        return cleaned

    def validate(self, attrs):
        if not attrs.get("product_id") and not attrs.get("product_name"):
            raise serializers.ValidationError(
                "Informe 'product_id' ou 'product_name' para realizar a compra."
            )
        return attrs


class PetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pet
        fields = ["id", "name", "species", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_name(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("O nome do pet é obrigatório.")
        return cleaned

    def validate_species(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            raise serializers.ValidationError("A espécie do pet é obrigatória.")
        return cleaned


class BookingSerializer(serializers.ModelSerializer):
    pet_name = serializers.CharField(source="pet.name", read_only=True, default=None)
    service_name = serializers.CharField(
        source="service.get_name_display", read_only=True, default=None
    )
    product_name = serializers.CharField(
        source="product.name", read_only=True, default=None
    )
    quantity = serializers.IntegerField(default=1, min_value=1)
    total_price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
        allow_null=True,
    )
    date = serializers.DateTimeField(default=timezone.now)
    tipo = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "id",
            "pet",
            "pet_name",
            "service",
            "service_name",
            "product",
            "product_name",
            "quantity",
            "total_price",
            "date",
            "tipo",
        ]
        read_only_fields = [
            "id",
            "pet_name",
            "service_name",
            "product_name",
            "total_price",
            "tipo",
        ]

    def get_tipo(self, obj):
        if obj.product_id:
            return "produto"
        if obj.service_id:
            return "servico"
        return "outro"

    def validate(self, attrs):
        instance = self.instance
        service = attrs.get("service", instance.service if instance else None)
        product = attrs.get("product", instance.product if instance else None)

        if not service and not product:
            raise serializers.ValidationError(
                "Informe um 'service' ou um 'product' para criar o agendamento/pedido."
            )
        if service and product:
            raise serializers.ValidationError(
                "Um registro não pode conter 'service' e 'product' ao mesmo tempo."
            )
        return attrs
