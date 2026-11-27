"""URL patterns for newsletter and contact."""
from django.urls import path

from apps.notifications.views import contact_inquiry_view, newsletter_subscribe_view

urlpatterns = [
    path("newsletter", newsletter_subscribe_view, name="marketing-newsletter"),
    path("contact", contact_inquiry_view, name="marketing-contact"),
]

