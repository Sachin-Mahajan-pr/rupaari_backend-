"""Orders, OrderItems, OrderEvents, and GST Invoices for RUPAARI."""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords

from apps.core.models import BaseModel


class OrderStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PENDING_PAYMENT = "pending_payment", "Pending Payment"
    CONFIRMED = "confirmed", "Confirmed"
    PACKED = "packed", "Packed"
    SHIPPED = "shipped", "Shipped"
    OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
    DELIVERY_FAILED = "delivery_failed", "Delivery Failed"
    DELIVERED = "delivered", "Delivered"
    RTO = "rto", "Returned to Origin (RTO)"
    CLOSED = "closed", "Closed"
    RETURN_REQUESTED = "return_requested", "Return Requested"
    RETURN_APPROVED = "return_approved", "Return Approved"
    RETURN_REJECTED = "return_rejected", "Return Rejected"
    CANCELLED = "cancelled", "Cancelled"
    EXPIRED = "expired", "Expired"
    PAYMENT_FAILED = "payment_failed", "Payment Failed"


class PaymentStatus(models.TextChoices):
    UNPAID = "unpaid", "Unpaid"
    AUTHORIZED = "authorized", "Authorized"
    CAPTURED = "captured", "Captured"
    FAILED = "failed", "Failed"
    REFUNDED = "refunded", "Refunded"
    PARTIALLY_REFUNDED = "partially_refunded", "Partially Refunded"
    COD_PENDING = "cod_pending", "COD Pending (Collect on Delivery)"


class FulfilmentStatus(models.TextChoices):
    UNFULFILLED = "unfulfilled", "Unfulfilled"
    PACKED = "packed", "Packed"
    SHIPPED = "shipped", "Shipped"
    OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
    DELIVERED = "delivered", "Delivered"
    DELIVERY_FAILED = "delivery_failed", "Delivery Failed"
    RTO = "rto", "Returned to Origin (RTO)"


class Order(BaseModel):
    """Authoritative Order entity with frozen pricing and audit tracking."""

    order_no = models.CharField(max_length=64, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    guest_email = models.EmailField(blank=True)
    guest_phone = models.CharField(max_length=20, blank=True)

    status = models.CharField(
        max_length=32, choices=OrderStatus.choices, default=OrderStatus.DRAFT, db_index=True
    )
    payment_status = models.CharField(
        max_length=32, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID, db_index=True
    )
    fulfilment_status = models.CharField(
        max_length=32,
        choices=FulfilmentStatus.choices,
        default=FulfilmentStatus.UNFULFILLED,
        db_index=True,
    )

    # Server-frozen totals in paise (Rule 2 & 4)
    subtotal = models.PositiveIntegerField(help_text="Items subtotal in paise")
    discount = models.PositiveIntegerField(default=0, help_text="Discount applied in paise")
    shipping = models.PositiveIntegerField(default=0, help_text="Shipping fee in paise")
    cod_fee = models.PositiveIntegerField(default=0, help_text="Cash On Delivery fee in paise")
    tax = models.PositiveIntegerField(default=0, help_text="Total GST in paise")
    total = models.PositiveIntegerField(help_text="Net order payable in paise")
    currency = models.CharField(max_length=10, default="INR")

    # Address snapshots (JSON)
    shipping_address = models.JSONField(
        help_text="Immutable snapshot of shipping address at order time"
    )
    billing_address = models.JSONField(
        null=True, blank=True, help_text="Immutable snapshot of billing address"
    )

    gift_wrap = models.BooleanField(default=False)
    notes = models.TextField(blank=True, help_text="Customer instruction or staff internal notes")

    # Analytics Attribution
    utm_source = models.CharField(max_length=128, blank=True)
    utm_medium = models.CharField(max_length=128, blank=True)
    utm_campaign = models.CharField(max_length=128, blank=True)

    placed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)

    history = HistoricalRecords()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Order"
        verbose_name_plural = "Orders"
        indexes = [
            models.Index(fields=["order_no"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["placed_at"]),
        ]

    def __str__(self):
        return f"{self.order_no} ({self.get_status_display()}) - ₹{self.total / 100:,.0f}"

    @property
    def total_in_rupees(self) -> float:
        return self.total / 100.0


class OrderItem(BaseModel):
    """Line items within an order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    variant = models.ForeignKey(
        "catalog.Variant", on_delete=models.PROTECT, related_name="order_items"
    )
    title_snapshot = models.CharField(max_length=255)
    sku = models.CharField(max_length=64)
    qty = models.PositiveIntegerField(default=1)
    unit_price = models.PositiveIntegerField(help_text="Selling price per unit in paise")
    tax = models.PositiveIntegerField(default=0, help_text="GST per line in paise")
    discount = models.PositiveIntegerField(default=0)
    image_snapshot = models.CharField(max_length=500, blank=True)
    gift_wrap = models.BooleanField(default=False)
    gift_message = models.TextField(blank=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "Order Item"
        verbose_name_plural = "Order Items"

    def __str__(self):
        return f"{self.qty}x {self.sku} ({self.title_snapshot})"


class OrderEvent(BaseModel):
    """Customer-facing and internal audit log of order lifecycle state transitions."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    type = models.CharField(max_length=64, db_index=True)
    from_status = models.CharField(max_length=32, blank=True)
    to_status = models.CharField(max_length=32, blank=True)
    actor_type = models.CharField(max_length=32, default="system")
    actor = models.CharField(max_length=128, blank=True)
    payload = models.JSONField(default=dict)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "Order Event"
        verbose_name_plural = "Order Events"

    def __str__(self):
        return f"{self.order.order_no} [{self.type}]: {self.from_status} -> {self.to_status}"


class Invoice(BaseModel):
    """GST-compliant tax invoice with sequential fiscal numbering."""

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="invoice")
    invoice_number = models.CharField(max_length=64, unique=True, db_index=True)
    financial_year = models.CharField(max_length=16, help_text="e.g. 2026-27")
    pdf_file = models.FileField(upload_to="invoices/", blank=True, null=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-issued_at"]
        verbose_name = "GST Invoice"
        verbose_name_plural = "GST Invoices"

    def __str__(self):
        return f"Invoice {self.invoice_number} for {self.order.order_no}"
