"""Orders admin registration with Unfold styling."""

from django.contrib import admin, messages
from django.utils.html import format_html
from simple_history.admin import SimpleHistoryAdmin
from unfold.admin import ModelAdmin, TabularInline

from apps.orders.models import Invoice, Order, OrderEvent, OrderItem, OrderStatus
from apps.orders.services import transition_order_status


class OrderItemInline(TabularInline):
    model = OrderItem
    extra = 0
    fields = ["sku", "title_snapshot", "qty", "unit_price_display", "image_preview", "gift_wrap"]
    readonly_fields = [
        "sku",
        "title_snapshot",
        "qty",
        "unit_price_display",
        "image_preview",
        "gift_wrap",
    ]

    def unit_price_display(self, obj):
        if not obj or obj.unit_price is None:
            return "—"
        return f"₹{obj.unit_price / 100:,.2f}"

    unit_price_display.short_description = "Unit Price"

    def image_preview(self, obj):
        if obj and obj.image_snapshot:
            return format_html(
                '<img src="{}" style="width: 36px; height: 48px; object-fit: cover;" />',
                obj.image_snapshot,
            )
        return ""

    image_preview.short_description = "Photo"


class OrderEventInline(TabularInline):
    model = OrderEvent
    extra = 0
    fields = ["created_at", "type", "from_status", "to_status", "actor_type", "actor", "payload"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(SimpleHistoryAdmin, ModelAdmin):
    list_display = [
        "order_no",
        "customer_display",
        "status",
        "payment_status",
        "fulfilment_status",
        "total_display",
        "placed_at",
    ]
    list_filter = ["status", "payment_status", "fulfilment_status", "gift_wrap", "placed_at"]
    search_fields = ["order_no", "user__phone", "guest_phone", "guest_email"]
    inlines = [OrderItemInline, OrderEventInline]
    actions = ["action_mark_packed", "action_cancel_order"]

    def customer_display(self, obj):
        if obj.user:
            return f"{obj.user.phone} ({obj.user.full_name or 'Customer'})"
        return f"{obj.guest_phone} (Guest)"

    customer_display.short_description = "Customer"

    def total_display(self, obj):
        if not obj or obj.total is None:
            return "—"
        return f"₹{obj.total / 100:,.2f}"

    total_display.short_description = "Order Total"

    @admin.action(description="Mark selected orders as PACKED (Quality checked & ready)")
    def action_mark_packed(self, request, queryset):
        count = 0
        for order in queryset:
            if order.status == OrderStatus.CONFIRMED:
                transition_order_status(
                    order=order,
                    to_status=OrderStatus.PACKED,
                    actor_type="staff",
                    actor=request.user.phone,
                )
                count += 1
        self.message_user(request, f"Marked {count} order(s) as Packed.", messages.SUCCESS)

    @admin.action(description="Cancel selected orders (Release stock & trigger refund)")
    def action_cancel_order(self, request, queryset):
        count = 0
        for order in queryset:
            if order.status in (OrderStatus.CONFIRMED, OrderStatus.PACKED):
                transition_order_status(
                    order=order,
                    to_status=OrderStatus.CANCELLED,
                    actor_type="staff",
                    actor=request.user.phone,
                    payload={"reason": f"Cancelled by staff user {request.user.phone}"},
                )
                count += 1
        self.message_user(request, f"Cancelled {count} order(s).", messages.SUCCESS)


@admin.register(Invoice)
class InvoiceAdmin(ModelAdmin):
    list_display = ["invoice_number", "order", "financial_year", "issued_at"]
    search_fields = ["invoice_number", "order__order_no"]
    readonly_fields = [f.name for f in Invoice._meta.fields]

    def has_add_permission(self, request):
        return False
