"""Pricing admin registration with Unfold styling."""

from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from unfold.admin import ModelAdmin

from apps.pricing.models import Coupon, CouponRedemption


@admin.register(Coupon)
class CouponAdmin(SimpleHistoryAdmin, ModelAdmin):
    list_display = [
        "code",
        "type",
        "value_display",
        "min_cart_display",
        "usage_count",
        "usage_limit",
        "is_active",
        "starts_at",
        "ends_at",
    ]
    list_filter = ["type", "is_active", "starts_at", "ends_at"]
    search_fields = ["code"]

    def value_display(self, obj):
        if not obj or obj.value is None:
            return "—"
        if obj.type == "percent":
            return f"{obj.value}%"
        elif obj.type == "flat":
            return f"₹{obj.value / 100:,.0f}"
        return "Free Shipping"

    value_display.short_description = "Discount Value"

    def min_cart_display(self, obj):
        if not obj or obj.min_cart_paise is None:
            return "—"
        return f"₹{obj.min_cart_paise / 100:,.0f}"

    min_cart_display.short_description = "Min Cart"


@admin.register(CouponRedemption)
class CouponRedemptionAdmin(ModelAdmin):
    list_display = ["coupon", "user", "order_id", "discount_display", "created_at"]
    search_fields = ["coupon__code", "user__phone", "order_id"]
    readonly_fields = [f.name for f in CouponRedemption._meta.fields]

    def discount_display(self, obj):
        if not obj or obj.discount_paise is None:
            return "—"
        return f"₹{obj.discount_paise / 100:,.2f}"

    discount_display.short_description = "Discount Given"

    def has_add_permission(self, request):
        return False
