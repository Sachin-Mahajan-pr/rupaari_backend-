"""URL pattern for storefront delivery check."""

from django.urls import path

from apps.shipping.views_delivery import delivery_check_view

urlpatterns = [
    path("check", delivery_check_view, name="delivery-check"),
]
