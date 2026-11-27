"""URL patterns for customer orders and tracking."""

from django.urls import path

from apps.orders.views import (
    order_cancel_view,
    order_detail_view,
    order_invoice_view,
    order_list_view,
    order_track_view,
)
from apps.returns.views import order_return_create_view

urlpatterns = [
    path("", order_list_view, name="order-list"),
    path("track", order_track_view, name="order-track"),
    path("<uuid:order_id>", order_detail_view, name="order-detail"),
    path("<uuid:order_id>/cancel", order_cancel_view, name="order-cancel"),
    path("<uuid:order_id>/invoice", order_invoice_view, name="order-invoice"),
    path("<uuid:order_id>/returns", order_return_create_view, name="order-return-create"),
]
