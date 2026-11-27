"""Pricing, Coupon, and Tax Slab models for RUPAARI."""

from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from apps.core.models import BaseModel


class CouponType(models.TextChoices):
    PERCENT = "percent", "Percentage Discount (%)"
    FLAT = "flat", "Flat Amount Discount (Paise)"
    FREE_SHIPPING = "free_shipping", "Free Shipping"


class Coupon(BaseModel):
    """Promotional coupon codes with time, usage, and minimum cart limits."""

    code = models.CharField(max_length=64, unique=True, db_index=True)
    type = models.CharField(max_length=20, choices=CouponType.choices, default=CouponType.PERCENT)
    value = models.PositiveIntegerField(
        help_text="Percentage (e.g. 10 for 10%) or paise amount (e.g. 100000 for ₹1,000)"
    )
    min_cart_paise = models.PositiveIntegerField(
        default=0, help_text="Minimum subtotal in paise required to apply"
    )
    max_discount_paise = models.PositiveIntegerField(
        null=True, blank=True, help_text="Cap on discount amount in paise"
    )

    starts_at = models.DateTimeField(default=timezone.now)
    ends_at = models.DateTimeField()

    usage_limit = models.PositiveIntegerField(
        default=1000, help_text="Total system-wide maximum redemptions"
    )
    usage_count = models.PositiveIntegerField(default=0)
    per_user_limit = models.PositiveIntegerField(
        default=1, help_text="Max redemptions allowed per customer"
    )

    is_active = models.BooleanField(default=True)
    stackable = models.BooleanField(
        default=False, help_text="Can be combined with automatic volume offers"
    )

    history = HistoricalRecords()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Coupon"
        verbose_name_plural = "Coupons"

    def __str__(self):
        return f"{self.code.upper()} ({self.get_type_display()})"

    @property
    def is_valid_now(self) -> bool:
        now = timezone.now()
        if not self.is_active:
            return False
        if not (self.starts_at <= now <= self.ends_at):
            return False
        if self.usage_count >= self.usage_limit:
            return False
        return True


class CouponRedemption(BaseModel):
    """Immutable log of coupon usage per user/order to enforce per-user limits."""

    coupon = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name="redemptions")
    user = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True)
    order_id = models.UUIDField()
    discount_paise = models.PositiveIntegerField()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Coupon Redemption"
        verbose_name_plural = "Coupon Redemptions"
