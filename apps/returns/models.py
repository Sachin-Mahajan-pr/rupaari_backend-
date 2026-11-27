"""Returns, Exchanges, Inspections, and Store Credit models for RUPAARI."""

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class ReturnType(models.TextChoices):
    RETURN = "return", "Return & Refund"
    EXCHANGE = "exchange", "Exchange for Another Piece"


class ReturnStatus(models.TextChoices):
    REQUESTED = "requested", "Return Requested"
    APPROVED = "approved", "Approved for Reverse Pickup"
    REJECTED = "rejected", "Rejected"
    PICKUP_SCHEDULED = "pickup_scheduled", "Reverse Pickup Scheduled"
    IN_TRANSIT = "in_transit", "In Transit to Vault"
    RECEIVED = "received", "Received at Vault"
    INSPECTED = "inspected", "Inspection Complete"
    RESOLVED = "resolved", "Resolved (Refund / Credit / Exchange Issued)"


class InspectionResult(models.TextChoices):
    PENDING = "pending", "Pending Inspection"
    ACCEPTED = "accepted", "Accepted (Pristine Condition with Tags)"
    DAMAGED = "damaged", "Damaged / Used (Reject or Quarantine)"
    ALTERED = "altered", "Blouse Stitched / Fall-Pico Done (Ineligible)"


class ReturnResolution(models.TextChoices):
    REFUND_ORIGINAL = "refund_original", "Refund to Original Payment Method"
    STORE_CREDIT = "store_credit", "Store Credit (+ Retention Bonus)"
    EXCHANGE_ORDER = "exchange_order", "Replacement Saree Order"


class ReturnRequest(BaseModel):
    """Customer return or exchange request with full inspection audit trail."""

    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="returns")
    item = models.ForeignKey(
        "orders.OrderItem", on_delete=models.CASCADE, related_name="return_requests"
    )
    type = models.CharField(max_length=20, choices=ReturnType.choices, default=ReturnType.RETURN)
    desired_size = models.CharField(
        max_length=16,
        blank=True,
        default="",
        help_text="Requested replacement size for apparel size exchanges",
    )
    exchange_variant = models.ForeignKey(
        "catalog.Variant",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="exchange_requests",
    )
    reason_code = models.CharField(
        max_length=64,
        help_text="e.g. color_variation, fabric_feel, defective, wrong_item, size_too_small, size_too_large",
    )
    notes = models.TextField(blank=True)
    photos = models.JSONField(
        default=list, help_text="List of uploaded photos / unboxing video links"
    )
    status = models.CharField(
        max_length=32, choices=ReturnStatus.choices, default=ReturnStatus.REQUESTED, db_index=True
    )

    # Reverse logistics
    pickup_shipment = models.ForeignKey(
        "shipping.Shipment", on_delete=models.SET_NULL, null=True, blank=True
    )

    # Inspection
    inspection_result = models.CharField(
        max_length=32, choices=InspectionResult.choices, default=InspectionResult.PENDING
    )
    inspection_notes = models.TextField(blank=True)
    inspection_photos = models.JSONField(default=list)
    inspected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inspected_returns",
    )
    inspected_at = models.DateTimeField(null=True, blank=True)

    # Resolution
    resolution = models.CharField(
        max_length=32, choices=ReturnResolution.choices, null=True, blank=True
    )
    exchange_order = models.ForeignKey(
        "orders.Order",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_exchange",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Return Request"
        verbose_name_plural = "Return Requests"

    def __str__(self):
        return f"{self.get_type_display()} for {self.order.order_no} [{self.status}]"


class StoreCredit(BaseModel):
    """Customer store credit balance for returns or promotions."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="store_credits"
    )
    amount = models.PositiveIntegerField(help_text="Initial credit amount in paise")
    balance = models.PositiveIntegerField(help_text="Current available balance in paise")
    bonus_percentage = models.PositiveIntegerField(
        default=5, help_text="Bonus percentage added for retention"
    )
    source = models.CharField(max_length=64, default="return_resolution")
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Store Credit"
        verbose_name_plural = "Store Credits"

    def __str__(self):
        return f"StoreCredit for {self.user.phone}: Available ₹{self.balance / 100:,.0f}"
