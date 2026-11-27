"""FilterSet for product browsing."""

import django_filters
from django.db.models import Q

from apps.catalog.models import Product, ZariType


class ProductFilter(django_filters.FilterSet):
    product_type = django_filters.CharFilter(lookup_expr="iexact")
    collection = django_filters.CharFilter(field_name="collections__slug")
    weave = django_filters.CharFilter(lookup_expr="iexact")
    region = django_filters.CharFilter(lookup_expr="iexact")
    color = django_filters.CharFilter(method="filter_color")
    zari = django_filters.ChoiceFilter(field_name="zari_type", choices=ZariType.choices)
    occasion = django_filters.CharFilter(method="filter_occasion")
    size = django_filters.CharFilter(
        field_name="variants__size", lookup_expr="iexact", distinct=True
    )
    style = django_filters.CharFilter(lookup_expr="iexact")
    neck = django_filters.CharFilter(lookup_expr="iexact")
    sleeve = django_filters.CharFilter(lookup_expr="iexact")
    kurti_length = django_filters.CharFilter(lookup_expr="iexact")
    fabric_category = django_filters.CharFilter(lookup_expr="iexact")
    min_price = django_filters.NumberFilter(method="filter_min_price")
    max_price = django_filters.NumberFilter(method="filter_max_price")
    in_stock = django_filters.BooleanFilter(method="filter_in_stock")

    class Meta:
        model = Product
        fields = [
            "product_type",
            "collection",
            "weave",
            "region",
            "color",
            "zari",
            "occasion",
            "size",
            "style",
            "neck",
            "sleeve",
            "kurti_length",
            "fabric_category",
            "min_price",
            "max_price",
            "in_stock",
        ]

    def filter_color(self, queryset, name, value):
        return queryset.filter(
            Q(primary_color__iexact=value)
            | Q(secondary_color__iexact=value)
            | Q(variants__color_name__iexact=value)
            | Q(media__color_name__iexact=value)
        ).distinct()

    def filter_occasion(self, queryset, name, value):
        return queryset.filter(occasions__contains=value.lower())

    def filter_min_price(self, queryset, name, value):
        # value in rupees or paise
        val_paise = int(value * 100) if value < 100000 else int(value)
        return queryset.filter(variants__price_paise__gte=val_paise).distinct()

    def filter_max_price(self, queryset, name, value):
        val_paise = int(value * 100) if value < 100000 else int(value)
        return queryset.filter(variants__price_paise__lte=val_paise).distinct()

    def filter_in_stock(self, queryset, name, value):
        if value:
            return queryset.filter(
                Q(stock_model="made_to_order")
                | Q(
                    variants__inventory__on_hand__gt=django_filters.rest_framework.filters.F(
                        "variants__inventory__reserved"
                    )
                )
            ).distinct()
        return queryset
