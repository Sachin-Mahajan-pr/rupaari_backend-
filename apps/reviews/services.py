"""Customer review service ensuring verified purchase rules and feature flag checks."""
from typing import Any, Dict, List, Optional
from apps.catalog.models import Product
from apps.core.models import FeatureFlag
from apps.orders.models import Order, OrderStatus
from apps.reviews.models import Review


def create_verified_review(
    *,
    user,
    product_id: str,
    rating: int,
    body: str,
    title: str = "",
    photos: Optional[List[str]] = None,
) -> Review:
    """Verifies that the user has a DELIVERED order for this saree before creating a review."""
    if not FeatureFlag.is_enabled("customer_reviews"):
        raise PermissionError("Reviews feature is currently disabled.")

    if not (1 <= rating <= 5):
        raise ValueError("Rating must be an integer between 1 and 5.")

    # Check verified purchase
    delivered_order = (
        Order.objects.filter(
            user=user,
            status=OrderStatus.DELIVERED,
            items__variant__product_id=product_id,
        )
        .first()
    )

    if not delivered_order:
        raise PermissionError("Only verified buyers who have received delivery can review this saree.")

    review = Review.objects.create(
        product_id=product_id,
        user=user,
        order=delivered_order,
        rating=rating,
        title=title,
        body=body,
        photos=photos or [],
        is_verified_buyer=True,
        is_approved=False,  # Needs staff moderation
    )
    return review

