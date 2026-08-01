from django.urls import path
from . import views

urlpatterns = [
    # Páginas
    path('', views.home_view, name='home'),
    path('contato/', views.contato_view, name='pagina_contato'),
    path('produtos-pagina/', views.produtos_view, name='pagina_produtos'),
    path('servicos-pagina/', views.service_view, name='pagina_servicos'),
    path('chat/', views.chatbot_view, name='chat'),
    
    # APIs
    path('products/buy/', views.comprar_produto, name='comprar_produto'),
    path('api/produtos/', views.listar_produtos, name='listar_produtos'),
    path('api/chat/', views.chatbot_api, name='chatbot_api'),
    path('api/confirmar/', views.confirmar_agendamento, name='confirmar_agendamento'),
    
    # 🔥 ADICIONE ESTA LINHA PARA O CHATBOT CONFIRMAR
    path('chatbot/confirmar/', views.confirmar_agendamento, name='chatbot_confirmar'),
    
]