"""URL patterns for payment endpoints."""

from django.urls import path

from apps.payments.views import payment_verify_view

urlpatterns = [
    path("verify", payment_verify_view, name="payments-verify"),
]
