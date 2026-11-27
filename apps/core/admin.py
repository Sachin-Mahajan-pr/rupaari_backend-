"""Core admin registration with Unfold styling."""

from django.contrib import admin
from unfold.admin import ModelAdmin

from apps.core.models import AuditLog, FeatureFlag, IdempotencyKey, SiteSettings


@admin.register(AuditLog)
class AuditLogAdmin(ModelAdmin):
    list_display = ["created_at", "actor", "action", "model", "object_id", "ip"]
    list_filter = ["action", "model", "created_at"]
    search_fields = ["model", "object_id", "actor__phone", "ip"]
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(IdempotencyKey)
class IdempotencyKeyAdmin(ModelAdmin):
    list_display = ["key", "user", "endpoint", "response_code", "created_at"]
    search_fields = ["key", "endpoint", "user__phone"]
    readonly_fields = [f.name for f in IdempotencyKey._meta.fields]

    def has_add_permission(self, request):
        return False


@admin.register(FeatureFlag)
class FeatureFlagAdmin(ModelAdmin):
    list_display = ["name", "is_active", "description", "updated_at"]
    list_editable = ["is_active"]
    search_fields = ["name", "description"]


@admin.register(SiteSettings)
class SiteSettingsAdmin(ModelAdmin):
    fieldsets = (
        ("Order & Returns Policy", {"fields": ("return_window_days", "reservation_minutes")}),
        (
            "Pricing & Thresholds (in Paise)",
            {
                "fields": (
                    "free_shipping_threshold_paise",
                    "default_shipping_fee_paise",
                    "gift_wrap_fee_paise",
                    "insurance_threshold_paise",
                )
            },
        ),
        (
            "Cash On Delivery Rules",
            {"fields": ("cod_enabled", "cod_max_limit_paise", "cod_fee_paise")},
        ),
        (
            "Customer Support & DPDP Contacts",
            {
                "fields": (
                    "support_email",
                    "support_phone",
                    "support_whatsapp",
                    "grievance_officer_name",
                    "grievance_officer_email",
                )
            },
        ),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
