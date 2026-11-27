"""URL patterns for inbound webhooks."""
from django.urls import path

from apps.payments.views import (
    cms_webhook_view,
    razorpay_webhook_view,
    shipping_webhook_view,
    whatsapp_webhook_view,
)

urlpatterns = [
    path("razorpay", razorpay_webhook_view, name="webhook-razorpay"),
    path("shipping", shipping_webhook_view, name="webhook-shipping"),
    path("whatsapp", whatsapp_webhook_view, name="webhook-whatsapp"),
    path("cms", cms_webhook_view, name="webhook-cms"),
]

