"""Inventory admin registration with Unfold styling."""
from django.contrib import admin, messages
from django.shortcuts import redirect, render
from django.urls import path
from unfold.admin import ModelAdmin
from apps.inventory.models import Inventory, StockMovement
from apps.inventory.services import adjust_inventory, mark_as_sold_offline


@admin.register(Inventory)
class InventoryAdmin(ModelAdmin):
    list_display = ["variant_sku", "saree_title", "on_hand", "reserved", "available_display", "location", "is_low_stock"]
    list_filter = ["location"]
    search_fields = ["variant__sku", "variant__product__title"]
    readonly_fields = ["reserved", "created_at", "updated_at"]
    actions = ["action_mark_sold_offline"]

    def variant_sku(self, obj):
        return obj.variant.sku
    variant_sku.short_description = "SKU"

    def saree_title(self, obj):
        return obj.variant.product.title
    saree_title.short_description = "Saree"

    def available_display(self, obj):
        return obj.available_qty
    available_display.short_description = "Available to Buy"

    def is_low_stock(self, obj):
        return obj.available_qty <= obj.reorder_level
    is_low_stock.boolean = True
    is_low_stock.short_description = "Low Stock?"

    @admin.action(description="Mark selected pieces as Sold Offline (WhatsApp / Showroom)")
    def action_mark_sold_offline(self, request, queryset):
        count = 0
        for inv in queryset:
            if inv.available_qty > 0:
                mark_as_sold_offline(
                    variant_id=inv.variant.id,
                    qty=1,
                    actor=request.user,
                    note=f"Bulk offline sale action by {request.user.phone}",
                )
                count += 1
        self.message_user(request, f"Marked {count} item(s) as sold offline.", messages.SUCCESS)


@admin.register(StockMovement)
class StockMovementAdmin(ModelAdmin):
    list_display = ["created_at", "type", "variant", "qty", "ref_type", "ref_id", "actor", "note"]
    list_filter = ["type", "created_at"]
    search_fields = ["variant__sku", "ref_id", "note", "actor__phone"]
    readonly_fields = [f.name for f in StockMovement._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

