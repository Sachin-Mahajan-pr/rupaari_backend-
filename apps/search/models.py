"""Search analytics and log models for RUPAARI."""

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class SearchQueryLog(BaseModel):
    """Tracks search queries, result yields, and user trends."""

    query = models.CharField(max_length=255, db_index=True)
    results_count = models.PositiveIntegerField(default=0)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="search_queries",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Search Query Log"
        verbose_name_plural = "Search Query Logs"

    def __str__(self):
        return f"'{self.query}' -> {self.results_count} results ({self.created_at:%Y-%m-%d %H:%M})"
