from django.contrib import admin
from django.utils.html import format_html
from .models import Product, Service, Pet, Booking


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'preview_imagem', 'name', 'category', 'species',
        'price', 'old_price', 'stock_quantity', 'is_active'
    )
    list_editable = ('price', 'stock_quantity', 'is_active')
    list_filter = ('category', 'species', 'is_active', 'stock_quantity')
    search_fields = ('name', 'description')
    ordering = ('name',)
    list_per_page = 20

    fieldsets = (
        ('Informações Básicas', {
            'fields': ('name', 'description', 'category', 'species', 'is_active')
        }),
        ('Preços', {
            'fields': ('price', 'old_price', 'discount_badge')
        }),
        ('Estoque', {
            'fields': ('stock_quantity',)
        }),
        ('Imagem', {
            'fields': ('image', 'image_url'),
            'description': 'Faça upload de uma imagem OU cole uma URL. Se ambos estiverem vazios, usa placeholder.'
        }),
        ('Avaliações', {
            'fields': ('rating', 'rating_count')
        }),
    )

    def preview_imagem(self, obj):
        if obj.imagem_final:
            return format_html(
                '<img src="{}" style="width: 50px; height: 50px; object-fit: cover; border-radius: 6px;" />',
                obj.imagem_final
            )
        return "—"
    preview_imagem.short_description = "Imagem"


# Se você já tinha admin para Service, Pet, Booking, mantenha-os aqui.
# NÃO registre Product de novo em nenhum outro lugar.