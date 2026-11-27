"""Inventory and Stock Movement models for RUPAARI."""

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Inventory(BaseModel):
    """Real-time inventory levels per variant with database-level safety constraint."""

    variant = models.OneToOneField(
        "catalog.Variant", on_delete=models.PROTECT, related_name="inventory"
    )
    on_hand = models.PositiveIntegerField(default=0, help_text="Total physical pieces in warehouse")
    reserved = models.PositiveIntegerField(
        default=0, help_text="Pieces currently locked in active checkouts"
    )
    reorder_level = models.PositiveIntegerField(
        default=1, help_text="Threshold to trigger low stock alerts"
    )
    location = models.CharField(
        max_length=64,
        default="Chennai Central Vault",
        help_text="Physical rack or warehouse location",
    )

    class Meta:
        verbose_name = "Inventory Level"
        verbose_name_plural = "Inventory Levels"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(reserved__lte=models.F("on_hand")),
                name="inventory_reserved_lte_on_hand",
            )
        ]

    def __str__(self):
        return f"{self.variant.sku} (Available: {self.available_qty}/{self.on_hand})"

    @property
    def available_qty(self) -> int:
        return max(0, self.on_hand - self.reserved)

    @property
    def is_in_stock(self) -> bool:
        return self.available_qty > 0


class MovementType(models.TextChoices):
    RECEIVE = "receive", "Stock Received from Weaver"
    RESERVE = "reserve", "Checkout Reservation"
    RELEASE = "release", "Reservation Released (Expired / Cancelled)"
    SALE = "sale", "Committed Sale (Payment Captured)"
    RETURN = "return", "Restocked Return"
    ADJUST = "adjust", "Audit Adjustment"
    OFFLINE_SALE = "offline_sale", "Offline / WhatsApp Direct Sale"


class StockMovement(BaseModel):
    """Immutable, append-only stock transaction ledger."""

    variant = models.ForeignKey(
        "catalog.Variant", on_delete=models.PROTECT, related_name="stock_movements"
    )
    type = models.CharField(max_length=32, choices=MovementType.choices, db_index=True)
    qty = models.IntegerField(help_text="Signed or unsigned quantity affected")
    ref_type = models.CharField(
        max_length=64, blank=True, help_text="e.g. order, return, adjustment_audit"
    )
    ref_id = models.CharField(
        max_length=128, blank=True, help_text="UUID or reference number of associated entity"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )
    note = models.TextField(blank=True, help_text="Mandatory reason for manual adjustments")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Stock Movement"
        verbose_name_plural = "Stock Movements"
        indexes = [
            models.Index(fields=["variant", "type"]),
            models.Index(fields=["ref_type", "ref_id"]),
        ]

    def __str__(self):
        return f"[{self.type.upper()}] {self.qty}x {self.variant.sku} ({self.created_at:%Y-%m-%d %H:%M})"
