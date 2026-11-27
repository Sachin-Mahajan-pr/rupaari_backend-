"""Core models for RUPAARI."""

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class SoftDeleteQuerySet(models.QuerySet):
    def delete(self):
        count = self.update(deleted_at=timezone.now())
        return count, {self.model._meta.label: count}

    def hard_delete(self):
        return super().delete()

    def alive(self):
        return self.filter(deleted_at__isnull=True)

    def dead(self):
        return self.filter(deleted_at__isnull=False)


class SoftDeleteManager(models.Manager):
    def get_queryset(self):
        return SoftDeleteQuerySet(self.model, using=self._db).filter(deleted_at__isnull=True)


class BaseModel(models.Model):
    """Abstract base model with UUID primary key, timestamps, and soft delete."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)

    objects = SoftDeleteManager()
    all_objects = models.Manager()

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def delete(self, using=None, keep_parents=False, hard=False):
        if hard:
            return super().delete(using=using, keep_parents=keep_parents)
        self.deleted_at = timezone.now()
        self.save(update_fields=["deleted_at", "updated_at"])

    def restore(self):
        self.deleted_at = None
        self.save(update_fields=["deleted_at", "updated_at"])


class AuditLog(models.Model):
    """Immutable audit log for actor actions across models."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=64, db_index=True)
    model = models.CharField(max_length=128, db_index=True)
    object_id = models.CharField(max_length=128, db_index=True)
    before = models.JSONField(null=True, blank=True)
    after = models.JSONField(null=True, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"

    def __str__(self):
        return (
            f"[{self.created_at:%Y-%m-%d %H:%M}] {self.action} on {self.model} ({self.object_id})"
        )


class IdempotencyKey(models.Model):
    """Idempotency key storage to protect checkout, payments and refunds."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=255, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="idempotency_keys",
    )
    endpoint = models.CharField(max_length=255)
    request_hash = models.CharField(max_length=64)
    response_code = models.IntegerField(default=200)
    response_body = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Idempotency Key"
        verbose_name_plural = "Idempotency Keys"

    def __str__(self):
        return f"IdempotencyKey({self.key} -> {self.endpoint})"


class FeatureFlag(BaseModel):
    """Database-driven feature flags for progressive rollouts."""

    name = models.CharField(max_length=64, unique=True)
    is_active = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = "Feature Flag"
        verbose_name_plural = "Feature Flags"

    def __str__(self):
        status = "ACTIVE" if self.is_active else "DISABLED"
        return f"{self.name} [{status}]"

    @classmethod
    def is_enabled(cls, name: str) -> bool:
        flag = cls.objects.filter(name=name, is_active=True).first()
        return flag is not None


class SiteSettings(BaseModel):
    """Singleton site settings for configurable operational constants."""

    singleton_id = models.IntegerField(default=1, unique=True, editable=False)

    # Policy and Operational Settings
    return_window_days = models.PositiveIntegerField(
        default=7, help_text="Default return window in days from delivery"
    )
    reservation_minutes = models.PositiveIntegerField(
        default=15, help_text="Cart checkout stock reservation lock duration"
    )

    # Financial thresholds in paise (integer)
    free_shipping_threshold_paise = models.PositiveIntegerField(
        default=500000, help_text="Order total above which shipping is free (in paise)"
    )
    default_shipping_fee_paise = models.PositiveIntegerField(
        default=25000, help_text="Standard shipping fee if threshold not met (in paise)"
    )
    gift_wrap_fee_paise = models.PositiveIntegerField(
        default=20000, help_text="Gift wrap charge per item (in paise)"
    )
    insurance_threshold_paise = models.PositiveIntegerField(
        default=2500000, help_text="Shipment value above which insurance is required (in paise)"
    )

    # Cash On Delivery
    cod_enabled = models.BooleanField(default=True, help_text="Master toggle for Cash On Delivery")
    cod_max_limit_paise = models.PositiveIntegerField(
        default=5000000, help_text="Maximum allowed order value for COD (in paise)"
    )
    cod_fee_paise = models.PositiveIntegerField(
        default=15000, help_text="Handling fee for COD orders (in paise)"
    )

    # Customer Support & Compliance
    support_email = models.EmailField(default="care@rupaari.com")
    support_phone = models.CharField(max_length=32, default="+91 98400 12345")
    support_whatsapp = models.CharField(max_length=32, default="+91 98400 12345")
    grievance_officer_name = models.CharField(max_length=128, default="Grievance Officer, RUPAARI")
    grievance_officer_email = models.EmailField(default="grievance@rupaari.com")

    class Meta:
        verbose_name = "Site Settings"
        verbose_name_plural = "Site Settings"

    def __str__(self):
        return "RUPAARI Global Site Settings"

    @classmethod
    def get_settings(cls) -> "SiteSettings":
        obj, _ = cls.objects.get_or_create(singleton_id=1)
        return obj

    @classmethod
    def get_solo(cls) -> "SiteSettings":
        return cls.get_settings()

    def save(self, *args, **kwargs):
        self.singleton_id = 1
        super().save(*args, **kwargs)
