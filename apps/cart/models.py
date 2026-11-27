"""Shopping Bag (Cart) models for RUPAARI."""

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class BagStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    MERGED = "merged", "Merged to Customer Account"
    ORDERED = "ordered", "Converted to Order"
    ABANDONED = "abandoned", "Abandoned"


class Bag(BaseModel):
    """Shopping bag supporting both authenticated users and anonymous guest tokens."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bags",
    )
    guest_token = models.CharField(max_length=64, null=True, blank=True, db_index=True)
    status = models.CharField(max_length=20, choices=BagStatus.choices, default=BagStatus.ACTIVE)
    coupon = models.ForeignKey("pricing.Coupon", on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "Shopping Bag"
        verbose_name_plural = "Shopping Bags"

    def __str__(self):
        owner = self.user.phone if self.user else f"Guest ({self.guest_token})"
        return f"Bag {self.id} for {owner} [{self.status}]"


class BagItem(BaseModel):
    """Individual item inside a shopping bag."""

    bag = models.ForeignKey(Bag, on_delete=models.CASCADE, related_name="items")
    variant = models.ForeignKey(
        "catalog.Variant", on_delete=models.CASCADE, related_name="bag_items"
    )
    qty = models.PositiveIntegerField(default=1)
    price_snapshot_paise = models.PositiveIntegerField(
        help_text="Snapshot of unit selling price at time of adding"
    )
    gift_wrap = models.BooleanField(default=False)
    gift_message = models.TextField(blank=True, help_text="Personal greeting message for gifting")

    class Meta:
        ordering = ["created_at"]
        unique_together = ("bag", "variant")
        verbose_name = "Bag Item"
        verbose_name_plural = "Bag Items"

    def __str__(self):
        return f"{self.qty}x {self.variant.sku} in Bag {self.bag.id}"
