"""Reviews admin registration with Unfold styling."""
from django.contrib import admin, messages
from unfold.admin import ModelAdmin

from apps.reviews.models import Review


@admin.register(Review)
class ReviewAdmin(ModelAdmin):
    list_display = ["product", "user", "rating", "is_verified_buyer", "is_approved", "created_at"]
    list_filter = ["is_approved", "rating", "is_verified_buyer"]
    search_fields = ["product__title", "user__phone", "body"]
    actions = ["action_approve_reviews", "action_reject_reviews"]

    @admin.action(description="Approve selected customer reviews for public display")
    def action_approve_reviews(self, request, queryset):
        count = queryset.update(is_approved=True)
        self.message_user(request, f"Approved {count} review(s).", messages.SUCCESS)

    @admin.action(description="Reject selected customer reviews")
    def action_reject_reviews(self, request, queryset):
        count = queryset.update(is_approved=False)
        self.message_user(request, f"Unapproved {count} review(s).", messages.SUCCESS)



