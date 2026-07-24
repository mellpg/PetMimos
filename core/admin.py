from django.contrib import admin
from .models import Booking, Pet, Product, Service


# ============================================================
# ADMIN: BOOKING
# ============================================================
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "service", "product", "date", "get_tipo")
    list_filter = ("service", "product", "date")
    search_fields = ("user__username", "service__name", "product__name")
    ordering = ("-date",)
    date_hierarchy = "date"

    def get_tipo(self, obj):
        if obj.service:
            return "Serviço"
        elif obj.product:
            return "Compra"
        return "-"

    get_tipo.short_description = "Tipo"


# ============================================================
# ADMIN: PET
# ============================================================
@admin.register(Pet)
class PetAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "species", "user")
    list_filter = ("species",)
    search_fields = ("name", "user__username")


# ============================================================
# ADMIN: PRODUCT
# ============================================================
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price", "stock_quantity")
    list_filter = ("price",)
    search_fields = ("name",)
    ordering = ("name",)


# ============================================================
# ADMIN: SERVICE
# ============================================================
@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price")
    list_filter = ("name",)
    search_fields = ("name",)
