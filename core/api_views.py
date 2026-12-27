from decimal import Decimal
import logging

from django.db import transaction
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Booking, Pet, Product, Service
from .permissions import IsAdminOrReadOnly, IsOwnerOrAdmin
from .serializers import (
    BookingSerializer,
    CompraProdutoSerializer,
    PetSerializer,
    ProductSerializer,
    ServiceSerializer,
)

logger = logging.getLogger(__name__)


class ProductListAPIView(generics.ListCreateAPIView):
    """Lista produtos publicamente; criação restrita a administradores."""

    queryset = Product.objects.all().order_by("id")
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]


class ProductDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Consulta pública; alteração e remoção restritas a administradores."""

    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]


class ServiceListAPIView(generics.ListAPIView):
    """Lista serviços disponíveis."""

    queryset = Service.objects.all().order_by("id")
    serializer_class = ServiceSerializer
    permission_classes = [AllowAny]


class BuyProductAPIView(APIView):
    """Compra autenticada via JWT com bloqueio de linha (select_for_update) e Decimal."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CompraProdutoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product_id = serializer.validated_data.get("product_id")
        product_name = serializer.validated_data.get("product_name")
        quantidade = serializer.validated_data["quantity"]

        try:
            with transaction.atomic():
                qs = Product.objects.select_for_update()
                if product_id:
                    produto = qs.filter(pk=product_id).first()
                else:
                    produto = qs.filter(name__icontains=product_name).first()

                if not produto:
                    return Response(
                        {"detail": "Produto não encontrado."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                if produto.stock_quantity <= 0:
                    return Response(
                        {"detail": f"Produto '{produto.name}' está esgotado."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if produto.stock_quantity < quantidade:
                    return Response(
                        {
                            "detail": (
                                f"Estoque insuficiente. Disponível: "
                                f"{produto.stock_quantity} unidades."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                total_price = (produto.price * Decimal(quantidade)).quantize(
                    Decimal("0.01")
                )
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

            logger.info(
                "Compra API realizada: booking_id=%s user_id=%s product_id=%s qty=%s total=%s",
                booking.id,
                request.user.id,
                produto.id,
                quantidade,
                total_price,
            )

            return Response(
                {
                    "success": True,
                    "message": f"Compra de '{produto.name}' realizada com sucesso!",
                    "booking_id": booking.id,
                    "produto": produto.name,
                    "quantidade_comprada": quantidade,
                    "valor_total": str(total_price),
                    "estoque_restante": produto.stock_quantity,
                    "data_compra": timezone.localtime(booking.date).strftime(
                        "%d/%m/%Y %H:%M"
                    ),
                },
                status=status.HTTP_201_CREATED,
            )
        except Exception:
            logger.exception(
                "Erro ao processar compra API para user_id=%s", request.user.id
            )
            return Response(
                {"detail": "Erro interno ao processar a compra."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class PetListCreateAPIView(generics.ListCreateAPIView):
    """Lista e cadastra pets do usuário autenticado (admin vê todos)."""

    serializer_class = PetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return Pet.objects.select_related("user").all().order_by("-created_at")
        return Pet.objects.filter(user=self.request.user).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PetDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Detalhe, atualização e remoção de pet protegidos por IsOwnerOrAdmin (403)."""

    queryset = Pet.objects.select_related("user").all()
    serializer_class = PetSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]


class BookingListCreateAPIView(generics.ListCreateAPIView):
    """Consulta e criação de agendamentos/compras do usuário autenticado."""

    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Booking.objects.select_related("user", "pet", "service", "product")
        if self.request.user.is_staff:
            return qs.all().order_by("-date")
        return qs.filter(user=self.request.user).order_by("-date")

    def perform_create(self, serializer):
        pet = serializer.validated_data.get("pet")
        if pet and not self.request.user.is_staff and pet.user_id != self.request.user.id:
            raise PermissionDenied("Você não pode agendar usando o pet de outro usuário.")

        service = serializer.validated_data.get("service")
        product = serializer.validated_data.get("product")
        quantity = serializer.validated_data.get("quantity", 1)

        with transaction.atomic():
            if product:
                locked_product = Product.objects.select_for_update().get(pk=product.pk)
                if locked_product.stock_quantity < quantity:
                    raise ValidationError(
                        {
                            "quantity": (
                                f"Estoque insuficiente. Disponível: "
                                f"{locked_product.stock_quantity} unidades."
                            )
                        }
                    )
                total_price = (locked_product.price * Decimal(quantity)).quantize(
                    Decimal("0.01")
                )
                locked_product.stock_quantity -= quantity
                locked_product.save(update_fields=["stock_quantity"])
                booking = serializer.save(
                    user=self.request.user,
                    product=locked_product,
                    service=None,
                    total_price=total_price,
                )
            else:
                total_price = (service.price * Decimal(quantity)).quantize(
                    Decimal("0.01")
                )
                booking = serializer.save(
                    user=self.request.user,
                    product=None,
                    service=service,
                    total_price=total_price,
                )

        logger.info(
            "Booking criado via API: booking_id=%s user_id=%s total=%s",
            booking.id,
            self.request.user.id,
            booking.total_price,
        )


class BookingDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Detalhe, atualização e cancelamento protegidos por IsOwnerOrAdmin (403)."""

    queryset = Booking.objects.select_related("user", "pet", "service", "product").all()
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def perform_update(self, serializer):
        instance = self.get_object()
        new_pet = serializer.validated_data.get("pet", instance.pet)
        if (
            new_pet
            and not self.request.user.is_staff
            and new_pet.user_id != self.request.user.id
        ):
            raise PermissionDenied("Você não pode associar o pet de outro usuário.")

        new_service = serializer.validated_data.get("service", instance.service)
        new_product = serializer.validated_data.get("product", instance.product)
        new_quantity = serializer.validated_data.get("quantity", instance.quantity)

        with transaction.atomic():
            if instance.product_id and new_product and new_product.pk == instance.product_id:
                locked_product = Product.objects.select_for_update().get(pk=new_product.pk)
                delta = new_quantity - instance.quantity
                if delta > 0 and locked_product.stock_quantity < delta:
                    raise ValidationError(
                        {
                            "quantity": (
                                f"Estoque insuficiente para aumentar quantidade. "
                                f"Disponível adicional: {locked_product.stock_quantity}."
                            )
                        }
                    )
                locked_product.stock_quantity -= delta
                locked_product.save(update_fields=["stock_quantity"])
                total_price = (locked_product.price * Decimal(new_quantity)).quantize(
                    Decimal("0.01")
                )
            elif instance.service_id and new_service:
                total_price = (new_service.price * Decimal(new_quantity)).quantize(
                    Decimal("0.01")
                )
            else:
                raise ValidationError(
                    "Para trocar o item de um agendamento/pedido, cancele e crie um novo."
                )

            serializer.save(total_price=total_price)

    def perform_destroy(self, instance):
        with transaction.atomic():
            if instance.product_id:
                locked_product = (
                    Product.objects.select_for_update()
                    .filter(pk=instance.product_id)
                    .first()
                )
                if locked_product:
                    locked_product.stock_quantity += instance.quantity
                    locked_product.save(update_fields=["stock_quantity"])
            booking_id = instance.id
            instance.delete()

        logger.info(
            "Booking cancelado via API: booking_id=%s user_id=%s",
            booking_id,
            self.request.user.id,
        )


class AdminBookingListAPIView(generics.ListAPIView):
    """Rota administrativa separada para consulta global de agendamentos e compras."""

    queryset = Booking.objects.select_related("user", "pet", "service", "product").all().order_by("-date")
    serializer_class = BookingSerializer
    permission_classes = [IsAdminUser]


class AdminProductListCreateAPIView(generics.ListCreateAPIView):
    """Rota administrativa separada para gestão do catálogo de produtos."""

    queryset = Product.objects.all().order_by("id")
    serializer_class = ProductSerializer
    permission_classes = [IsAdminUser]
