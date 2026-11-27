"""URL patterns for checkout endpoints."""

from django.urls import path

from apps.orders.views_checkout import (
    checkout_address_view,
    checkout_cod_otp_view,
    checkout_pay_view,
    checkout_start_view,
)

urlpatterns = [
    path("start", checkout_start_view, name="checkout-start"),
    path("address", checkout_address_view, name="checkout-address"),
    path("pay", checkout_pay_view, name="checkout-pay"),
    path("cod/otp", checkout_cod_otp_view, name="checkout-cod-otp"),
]
