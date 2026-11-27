"""URL patterns for Search and Suggestions."""
from django.urls import path, re_path
from apps.search.views import search_view, suggest_view

urlpatterns = [
    path("", search_view, name="search-query"),
    path("suggest", suggest_view, name="search-suggest"),
    path("suggest/", suggest_view, name="search-suggest-slash"),
]
