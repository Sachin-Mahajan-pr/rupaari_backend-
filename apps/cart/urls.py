"""URL patterns for Shopping Bag operations."""
from django.urls import path

from apps.cart.views import (
    bag_coupon_view,
    bag_item_add_view,
    bag_item_detail_view,
    bag_merge_view,
    bag_view,
)

urlpatterns = [
    path("", bag_view, name="bag-detail"),
    path("items", bag_item_add_view, name="bag-items-add"),
    path("items/<uuid:item_id>", bag_item_detail_view, name="bag-item-detail"),
    path("coupon", bag_coupon_view, name="bag-coupon"),
    path("merge", bag_merge_view, name="bag-merge"),
]

