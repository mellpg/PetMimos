from django.urls import path

from . import views
from .api_views import (
    AdminBookingListAPIView,
    AdminProductListCreateAPIView,
    BookingDetailAPIView,
    BookingListCreateAPIView,
    BuyProductAPIView,
    PetDetailAPIView,
    PetListCreateAPIView,
    ProductDetailAPIView,
    ProductListAPIView,
    ServiceListAPIView,
)

urlpatterns = [
    # PÁGINAS (HTML)
    path("contato/", views.contato_view, name="pagina_contato"),
    path("produtos-pagina/", views.produtos_view, name="pagina_produtos"),
    path("servicos-pagina/", views.service_view, name="pagina_servicos"),
    path("chat/", views.chatbot_view, name="chat"),

    # ROTAS DE SESSÃO (mantidas para compatibilidade do frontend HTML)
    path("products/buy/", views.comprar_produto, name="comprar_produto"),
    path("api/produtos/", views.listar_produtos, name="listar_produtos"),
    path("api/chat/", views.chatbot_api, name="chatbot_api"),
    path("api/confirmar/", views.confirmar_agendamento, name="confirmar_agendamento"),
    path("chatbot/confirmar/", views.confirmar_agendamento, name="chatbot_confirmar"),
    path("produtos/", views.listar_produtos, name="produtos_lista_json"),
    path("produtos/<int:produto_id>/comprar/", views.comprar_produto, name="comprar_produto_id"),
    path("api/auth/session-token/", views.session_token_view, name="session_token"),
    path("api/session/clear-welcome/", views.clear_welcome_session, name="clear_welcome_session"),

    # API DRF / JWT
    path("api/products/", ProductListAPIView.as_view(), name="api_product_list"),
    path("api/products/<int:pk>/", ProductDetailAPIView.as_view(), name="api_product_detail"),
    path("api/products/buy/", BuyProductAPIView.as_view(), name="api_product_buy"),
    path("api/services/", ServiceListAPIView.as_view(), name="api_service_list"),
    path("api/pets/", PetListCreateAPIView.as_view(), name="api_pet_list"),
    path("api/pets/<int:pk>/", PetDetailAPIView.as_view(), name="api_pet_detail"),
    path("api/bookings/", BookingListCreateAPIView.as_view(), name="api_booking_list"),
    path("api/bookings/<int:pk>/", BookingDetailAPIView.as_view(), name="api_booking_detail"),

    # ROTAS ADMINISTRATIVAS SEPARADAS (IsAdminUser)
    path("api/admin/bookings/", AdminBookingListAPIView.as_view(), name="api_admin_booking_list"),
    path("api/admin/products/", AdminProductListCreateAPIView.as_view(), name="api_admin_product_list"),
]
