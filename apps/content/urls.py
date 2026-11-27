"""URL patterns for headless Wagtail content."""
from django.urls import path

from apps.content.views import (
    home_content_view,
    journal_detail_view,
    journal_list_view,
    page_detail_view,
)

urlpatterns = [
    path("home", home_content_view, name="content-home"),
    path("pages/<slug:slug>", page_detail_view, name="content-page-detail"),
    path("journal", journal_list_view, name="content-journal-list"),
    path("journal/<slug:slug>", journal_detail_view, name="content-journal-detail"),
]

