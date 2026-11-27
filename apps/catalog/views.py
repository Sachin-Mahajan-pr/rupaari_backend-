"""Views for Catalogue: Products, Collections, and dynamic filter Facets."""
from django.conf import settings
from django.core.cache import cache
from django.db.models import Count, Max, Min
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from apps.catalog.filters import ProductFilter
from apps.catalog.models import Collection, Product, ProductStatus
from apps.catalog.serializers import (
    CollectionSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
)


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """Storefront product catalogue with caching, filtering, search, and ordering."""
    lookup_field = "slug"
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ProductFilter
    search_fields = ["title", "short_line", "description", "story", "weave", "region", "motifs"]
    ordering_fields = ["created_at", "title"]
    ordering = ["-created_at"]

    def get_queryset(self):
        # Staff can see all, customers only live products
        qs = Product.objects.all()
        if not (self.request.user and self.request.user.is_staff):
            qs = qs.filter(status=ProductStatus.LIVE)
        
        # Optimize queries to prevent N+1 queries (assertNumQueries compliance)
        return (   
            qs.prefetch_related(
                "media",
                "variants",
                "variants__inventory",
                "collections",
            )
        )

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductListSerializer


class CollectionViewSet(viewsets.ReadOnlyModelViewSet):
    """Storefront collections list and detail."""
    lookup_field = "slug"
    permission_classes = [permissions.AllowAny]
    serializer_class = CollectionSerializer
    queryset = Collection.objects.filter(is_active=True).prefetch_related("products")


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def facets_view(request):
    """GET /api/v1/facets
    Returns available filter dimensions and counts for storefront navigation.
    """
    cache_key = "rupaari_catalog_facets"
    cached_facets = cache.get(cache_key)
    if cached_facets:
        return Response(cached_facets)

    live_products = Product.objects.filter(status=ProductStatus.LIVE)
    prod_type = request.query_params.get("product_type")
    if prod_type:
        live_products = live_products.filter(product_type=prod_type)

    product_types = list(
        Product.objects.filter(status=ProductStatus.LIVE)
        .values("product_type")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    weaves = list(
        live_products.filter(weave__gt="")
        .values("weave")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    regions = list(
        live_products.filter(region__gt="")
        .values("region")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    colors = list(
        live_products.values("primary_color")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    zari_types = list(
        live_products.filter(zari_type__gt="")
        .values("zari_type")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    sizes = list(
        live_products.filter(variants__size__gt="")
        .values("variants__size")
        .annotate(count=Count("id", distinct=True))
        .order_by("variants__size")
    )
    styles = list(
        live_products.filter(style__gt="")
        .values("style")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    necks = list(
        live_products.filter(neck__gt="")
        .values("neck")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    sleeves = list(
        live_products.filter(sleeve__gt="")
        .values("sleeve")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    kurti_lengths = list(
        live_products.filter(kurti_length__gt="")
        .values("kurti_length")
        .annotate(count=Count("id"))
        .order_by("-count")
    )
    fabrics = list(
        live_products.filter(fabric_category__gt="")
        .values("fabric_category")
        .annotate(count=Count("id"))
        .order_by("-count")
    )

    facets_data = {
        "product_types": product_types,
        "weaves": weaves,
        "regions": regions,
        "colors": colors,
        "zari_types": zari_types,
        "sizes": sizes,
        "styles": styles,
        "necks": necks,
        "sleeves": sleeves,
        "kurti_lengths": kurti_lengths,
        "fabrics": fabrics,
        "occasions": ["wedding", "bridal", "festive", "puja", "evening", "gifting", "daily_wear", "office_wear"],
        "stock_models": ["one_of_one", "multi", "made_to_order"],
        "price_ranges": [
            {"label": "Under ₹15,000", "min": 0, "max": 1500000},
            {"label": "₹15,000 - ₹30,000", "min": 1500000, "max": 3000000},
            {"label": "₹30,000 - ₹50,000", "min": 3000000, "max": 5000000},
            {"label": "Above ₹50,000", "min": 5000000, "max": None},
        ],
    }
    cache.set(cache_key, facets_data, timeout=300)  # 5 min cache
    return Response(facets_data)

