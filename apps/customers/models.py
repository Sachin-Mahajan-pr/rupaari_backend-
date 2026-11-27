"""Customers models: Profile, Addresses, Wishlist, Consent, and DPDP tracking."""

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class AddressType(models.TextChoices):
    HOME = "home", "Home"
    WORK = "work", "Work"
    OTHER = "other", "Other"


class Address(BaseModel):
    """Customer shipping and billing address validated against serviceable pin codes."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="addresses"
    )
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    line1 = models.CharField(max_length=255)
    line2 = models.CharField(max_length=255, blank=True)
    landmark = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10, db_index=True)
    country = models.CharField(max_length=64, default="India")
    is_default = models.BooleanField(default=False)
    type = models.CharField(max_length=20, choices=AddressType.choices, default=AddressType.HOME)

    class Meta:
        ordering = ["-is_default", "-created_at"]
        verbose_name = "Customer Address"
        verbose_name_plural = "Customer Addresses"
        indexes = [
            models.Index(fields=["user", "is_default"]),
            models.Index(fields=["pincode"]),
        ]

    def __str__(self):
        return f"{self.name}, {self.city} - {self.pincode}"

    def save(self, *args, **kwargs):
        if self.is_default:
            # Clear default flag on user's other addresses
            Address.objects.filter(user=self.user, is_default=True).exclude(pk=self.pk).update(
                is_default=False
            )
        super().save(*args, **kwargs)


class Wishlist(BaseModel):
    """Customer wishlist items."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist_items"
    )
    product = models.ForeignKey(
        "catalog.Product", on_delete=models.CASCADE, related_name="wishlisted_by"
    )

    class Meta:
        unique_together = ("user", "product")
        ordering = ["-created_at"]
        verbose_name = "Wishlist Item"
        verbose_name_plural = "Wishlist Items"

    def __str__(self):
        return f"{self.user.phone} -> {self.product.title}"


class ConsentRecord(BaseModel):
    """Digital Personal Data Protection (DPDP) Act 2023 audit record."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="consent_records"
    )
    purpose = models.CharField(
        max_length=64, help_text="e.g., marketing_whatsapp, marketing_email, order_updates"
    )
    granted = models.BooleanField(default=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    source = models.CharField(max_length=64, default="checkout")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "DPDP Consent Record"
        verbose_name_plural = "DPDP Consent Records"

    def __str__(self):
        status_str = "GRANTED" if self.granted else "REVOKED"
        return f"{self.user.phone} - {self.purpose} [{status_str}]"


class DeletionRequest(BaseModel):
    """DPDP Act Right to Erasure request tracking."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="deletion_requests"
    )
    reason = models.TextField(blank=True)
    status = models.CharField(
        max_length=32,
        choices=[
            ("pending", "Pending Review"),
            ("completed", "Data Anonymized"),
            ("rejected", "Rejected"),
        ],
        default="pending",
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "DPDP Deletion Request"
        verbose_name_plural = "DPDP Deletion Requests"
