"""Payments, Gateways, and Refunds models for RUPAARI."""

from django.db import models

from apps.core.models import BaseModel


class PaymentProvider(models.TextChoices):
    RAZORPAY = "razorpay", "Razorpay"
    CASHFREE = "cashfree", "Cashfree"
    PHONEPE = "phonepe", "PhonePe"
    COD = "cod", "Cash On Delivery"


class PaymentRecordStatus(models.TextChoices):
    CREATED = "created", "Order Created on Gateway"
    AUTHORIZED = "authorized", "Payment Authorized"
    CAPTURED = "captured", "Payment Captured"
    FAILED = "failed", "Payment Failed"
    REFUNDED = "refunded", "Refunded"


class Payment(BaseModel):
    """Payment transaction record with cryptographic signature verification audit."""

    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="payments")
    provider = models.CharField(
        max_length=32, choices=PaymentProvider.choices, default=PaymentProvider.RAZORPAY
    )
    provider_order_id = models.CharField(max_length=128, db_index=True)
    provider_payment_id = models.CharField(
        max_length=128, unique=True, null=True, blank=True, db_index=True
    )
    method = models.CharField(
        max_length=64, blank=True, help_text="e.g. upi, card, netbanking, wallet"
    )
    amount = models.PositiveIntegerField(help_text="Amount in paise")
    currency = models.CharField(max_length=10, default="INR")
    status = models.CharField(
        max_length=32,
        choices=PaymentRecordStatus.choices,
        default=PaymentRecordStatus.CREATED,
        db_index=True,
    )
    signature_verified = models.BooleanField(default=False)
    failure_code = models.CharField(max_length=128, blank=True)
    failure_reason = models.TextField(blank=True)
    captured_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Payment"
        verbose_name_plural = "Payments"
        indexes = [
            models.Index(fields=["provider_order_id"]),
            models.Index(fields=["provider_payment_id"]),
        ]

    def __str__(self):
        return f"{self.provider.upper()} - {self.order.order_no} (₹{self.amount / 100:,.0f}) [{self.status}]"


class RefundStatus(models.TextChoices):
    INITIATED = "initiated", "Refund Initiated"
    PROCESSED = "processed", "Refund Processed by Gateway"
    FAILED = "failed", "Refund Failed"


class Refund(BaseModel):
    """Refund transaction record supporting full and partial refunds."""

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="refunds")
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="refunds")
    return_request = models.ForeignKey(
        "returns.ReturnRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="refunds",
    )
    amount = models.PositiveIntegerField(help_text="Refund amount in paise")
    status = models.CharField(
        max_length=32, choices=RefundStatus.choices, default=RefundStatus.INITIATED
    )
    provider_refund_id = models.CharField(max_length=128, unique=True, null=True, blank=True)
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Refund"
        verbose_name_plural = "Refunds"

    def __str__(self):
        return f"Refund {self.id} for {self.order.order_no} - ₹{self.amount / 100:,.0f} [{self.status}]"
