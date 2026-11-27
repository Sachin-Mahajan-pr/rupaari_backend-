"""Shipping and Fulfilment admin registration with Unfold styling."""

from django.contrib import admin, messages
from unfold.admin import ModelAdmin, TabularInline

from apps.orders.models import OrderStatus
from apps.orders.services import transition_order_status
from apps.shipping.models import PincodeServiceability, Shipment, ShipmentEvent


class ShipmentEventInline(TabularInline):
    model = ShipmentEvent
    extra = 0
    fields = ["event_time", "status", "location", "description"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Shipment)
class ShipmentAdmin(ModelAdmin):
    list_display = [
        "awb",
        "order_no",
        "courier",
        "status",
        "is_insured",
        "pickup_at",
        "delivered_at",
        "created_at",
    ]
    list_filter = ["courier", "status", "is_insured", "created_at"]
    search_fields = ["awb", "order__order_no"]
    inlines = [ShipmentEventInline]
    actions = ["action_mark_shipped"]

    def order_no(self, obj):
        return obj.order.order_no

    order_no.short_description = "Order"

    @admin.action(description="Mark selected shipments as SHIPPED (Handed to Courier)")
    def action_mark_shipped(self, request, queryset):
        count = 0
        for shipment in queryset:
            if shipment.order.status == OrderStatus.PACKED:
                transition_order_status(
                    order=shipment.order,
                    to_status=OrderStatus.SHIPPED,
                    actor_type="staff",
                    actor=request.user.phone,
                )
                shipment.status = "in_transit"
                shipment.save(update_fields=["status"])
                count += 1
        self.message_user(
            request, f"Updated {count} shipment(s) to In Transit / Shipped.", messages.SUCCESS
        )


@admin.register(PincodeServiceability)
class PincodeServiceabilityAdmin(ModelAdmin):
    list_display = [
        "pincode",
        "city",
        "state",
        "is_serviceable",
        "cod_available",
        "estimated_days_min",
        "estimated_days_max",
        "courier_name",
    ]
    list_filter = ["is_serviceable", "cod_available", "state"]
    search_fields = ["pincode", "city", "state"]
