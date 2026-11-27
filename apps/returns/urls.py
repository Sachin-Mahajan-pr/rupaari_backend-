"""URL patterns for returns."""
from django.urls import path
from apps.returns.views import (
    order_return_create_view,
    return_detail_view,
    return_photos_upload_view,
)

urlpatterns = [
    path("<uuid:return_id>", return_detail_view, name="returns-detail"),
    path("<uuid:return_id>/photos", return_photos_upload_view, name="returns-photos"),
]

