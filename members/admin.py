from django.contrib import admin
from .models import Perfil


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "data_atualizacao")
    search_fields = ("user__username", "user__email")
    list_filter = ("data_atualizacao",)