"""Logistics, Shipments, and Serviceability models for RUPAARI."""

from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class PincodeServiceability(BaseModel):
    """Pincode level delivery feasibility and COD eligibility."""

    pincode = models.CharField(max_length=10, unique=True, db_index=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    is_serviceable = models.BooleanField(default=True)
    cod_available = models.BooleanField(default=True)
    estimated_days_min = models.PositiveIntegerField(default=2)
    estimated_days_max = models.PositiveIntegerField(default=4)
    courier_name = models.CharField(max_length=64, default="Shiprocket")

    class Meta:
        verbose_name = "Pincode Serviceability"
        verbose_name_plural = "Pincode Serviceabilities"
        indexes = [
            models.Index(fields=["pincode"]),
        ]

    def __str__(self):
        status = "Serviceable" if self.is_serviceable else "Unserviceable"
        return f"{self.pincode} ({self.city}, {self.state}) - {status}"


class ShipmentStatus(models.TextChoices):
    MANIFESTED = "manifested", "Manifested / Ready for Pickup"
    IN_TRANSIT = "in_transit", "In Transit"
    OUT_FOR_DELIVERY = "out_for_delivery", "Out for Delivery"
    DELIVERED = "delivered", "Delivered"
    DELIVERY_FAILED = "delivery_failed", "Delivery Failed"
    RTO = "rto", "Returned to Origin (RTO)"


class Shipment(BaseModel):
    """Outbound courier shipment for an order."""

    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="shipments")
    courier = models.CharField(max_length=64, default="Shiprocket")
    awb = models.CharField(max_length=128, unique=True, db_index=True)
    label_file = models.FileField(upload_to="shipments/labels/", blank=True, null=True)
    status = models.CharField(
        max_length=32,
        choices=ShipmentStatus.choices,
        default=ShipmentStatus.MANIFESTED,
        db_index=True,
    )
    is_insured = models.BooleanField(default=False)
    insurance_amount_paise = models.PositiveIntegerField(default=0)
    pickup_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Shipment"
        verbose_name_plural = "Shipments"

    def __str__(self):
        return f"{self.courier} - AWB: {self.awb} ({self.status})"


class ShipmentEvent(BaseModel):
    """Individual tracking events for a shipment."""

    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(max_length=32)
    location = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    event_time = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-event_time"]
        verbose_name = "Shipment Event"
        verbose_name_plural = "Shipment Events"

    def __str__(self):
        return f"{self.shipment.awb} - {self.status} at {self.location}"
