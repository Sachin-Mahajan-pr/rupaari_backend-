"""Customer admin registration with Unfold styling."""

from django.contrib import admin
from unfold.admin import ModelAdmin

from apps.customers.models import Address, ConsentRecord, DeletionRequest, Wishlist


@admin.register(Address)
class AddressAdmin(ModelAdmin):
    list_display = ["name", "phone", "city", "state", "pincode", "type", "is_default", "user"]
    list_filter = ["type", "is_default", "state"]
    search_fields = ["name", "phone", "pincode", "city", "user__phone"]


@admin.register(Wishlist)
class WishlistAdmin(ModelAdmin):
    list_display = ["user", "product", "created_at"]
    search_fields = ["user__phone", "product__title", "product__slug"]


@admin.register(ConsentRecord)
class ConsentRecordAdmin(ModelAdmin):
    list_display = ["user", "purpose", "granted", "source", "created_at"]
    list_filter = ["granted", "purpose", "source"]
    search_fields = ["user__phone", "purpose"]
    readonly_fields = [f.name for f in ConsentRecord._meta.fields]

    def has_add_permission(self, request):
        return False


@admin.register(DeletionRequest)
class DeletionRequestAdmin(ModelAdmin):
    list_display = ["user", "status", "created_at", "processed_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["user__phone", "reason"]
