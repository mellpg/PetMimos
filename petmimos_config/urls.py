# petmimos_config/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
# dar acesso ao token
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework import routers

core = routers.DefaultRouter()
route.register(r'books', booksviewsets.BooksViewSet, basename="Books")
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('members.urls')),      
    path('', include('core.urls')),
    path('token/', TokenObtainPairView.as_view()),
    path('token/refresh/', TokenRefreshView.as_view()),        
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)