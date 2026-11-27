"""URL patterns for consultation booking."""
from django.urls import path

from apps.consultations.views import consultation_booking_view

urlpatterns = [
    path("", consultation_booking_view, name="consultations-book"),
]

