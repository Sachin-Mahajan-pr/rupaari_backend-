"""Customer Reviews models (Phase 2 - Feature Flag Protected)."""

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Review(BaseModel):
    """Verified buyer product review with photos and moderation status."""

    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews"
    )
    order = models.ForeignKey(
        "orders.Order", on_delete=models.SET_NULL, null=True, blank=True, related_name="reviews"
    )
    rating = models.PositiveSmallIntegerField(default=5, help_text="Rating 1 to 5 stars")
    title = models.CharField(max_length=255, blank=True)
    body = models.TextField()
    photos = models.JSONField(default=list, help_text="Customer uploaded review photos")
    is_verified_buyer = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False, db_index=True)

    class Meta:
        unique_together = ("product", "user", "order")
        ordering = ["-created_at"]
        verbose_name = "Customer Review"
        verbose_name_plural = "Customer Reviews"

    def __str__(self):
        status = "Approved" if self.is_approved else "Pending Moderation"
        return f"{self.rating}★ for {self.product.title} by {self.user.phone} [{status}]"
