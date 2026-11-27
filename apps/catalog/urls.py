"""URL patterns for products, collections, and facets."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.catalog.views import CollectionViewSet, ProductViewSet, facets_view

router = DefaultRouter(trailing_slash=False)
router.register("products", ProductViewSet, basename="product")
router.register("collections", CollectionViewSet, basename="collection")

urlpatterns = [
    path("facets", facets_view, name="catalog-facets"),
    path("", include(router.urls)),
]

