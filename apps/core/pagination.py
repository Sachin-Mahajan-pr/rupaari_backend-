"""Pagination classes for RUPAARI."""

from rest_framework.pagination import PageNumberPagination


class StandardPageNumberPagination(PageNumberPagination):
    """Default pagination: 24 items per page, up to 100 on demand."""

    page_size = 24
    page_size_query_param = "page_size"
    max_page_size = 100
