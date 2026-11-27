"""Payments admin registration with Unfold styling."""

from django.contrib import admin, messages
from unfold.admin import ModelAdmin, TabularInline

from apps.payments.models import Payment, Refund
from apps.payments.services import initiate_order_refund


class RefundInline(TabularInline):
    model = Refund
    extra = 0
    fields = ["created_at", "amount_display", "status", "provider_refund_id", "reason"]
    readonly_fields = fields

    def amount_display(self, obj):
        if not obj or obj.amount is None:
            return "—"
        return f"₹{obj.amount / 100:,.2f}"

    amount_display.short_description = "Amount"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(ModelAdmin):
    list_display = [
        "order_no",
        "provider",
        "provider_payment_id",
        "amount_display",
        "status",
        "signature_verified",
        "captured_at",
    ]
    list_filter = ["provider", "status", "signature_verified", "created_at"]
    search_fields = ["provider_payment_id", "provider_order_id", "order__order_no"]
    inlines = [RefundInline]
    readonly_fields = [f.name for f in Payment._meta.fields]
    actions = ["action_trigger_refund"]

    def order_no(self, obj):
        if not obj or not obj.order:
            return "—"
        return obj.order.order_no

    order_no.short_description = "Order"

    def amount_display(self, obj):
        if not obj or obj.amount is None:
            return "—"
        return f"₹{obj.amount / 100:,.2f}"

    amount_display.short_description = "Amount"

    def has_add_permission(self, request):
        return False

    @admin.action(description="Trigger Gateway Refund for selected payments (Owner Role Only)")
    def action_trigger_refund(self, request, queryset):
        # Sensitive action: verify user has Owner role or superuser
        is_owner = request.user.is_superuser or request.user.groups.filter(name="Owner").exists()
        if not is_owner:
            self.message_user(
                request,
                "Permission Denied: Only users in the 'Owner' group can authorize refunds.",
                messages.ERROR,
            )
            return

        count = 0
        for payment in queryset:
            if payment.status == "captured":
                initiate_order_refund(
                    order=payment.order,
                    amount=payment.amount,
                    reason=f"Staff refund authorized by {request.user.phone}",
                )
                count += 1
        self.message_user(request, f"Initiated {count} refund(s).", messages.SUCCESS)


@admin.register(Refund)
class RefundAdmin(ModelAdmin):
    list_display = ["order", "amount_display", "status", "provider_refund_id", "created_at"]
    search_fields = ["order__order_no", "provider_refund_id"]
    readonly_fields = [f.name for f in Refund._meta.fields]

    def amount_display(self, obj):
        return f"₹{obj.amount / 100:,.2f}"

    amount_display.short_description = "Refund Amount"

    def has_add_permission(self, request):
        return False
