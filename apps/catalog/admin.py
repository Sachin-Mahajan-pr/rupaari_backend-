"""Catalog admin registration with Unfold styling and import-export."""

from django.contrib import admin, messages
from django.utils.html import format_html
from import_export import resources
from import_export.admin import ImportExportModelAdmin
from simple_history.admin import SimpleHistoryAdmin
from unfold.admin import ModelAdmin, TabularInline

from apps.catalog.models import Collection, Media, Product, ProductCollection, Variant
from apps.inventory.models import Inventory


class VariantResource(resources.ModelResource):
    class Meta:
        model = Variant
        fields = (
            "id",
            "sku",
            "product__slug",
            "color_name",
            "color_hex",
            "mrp_paise",
            "price_paise",
            "gst_rate",
            "hsn_code",
        )


class VariantInline(TabularInline):
    model = Variant
    extra = 1
    fields = [
        "sku",
        "color_name",
        "size",
        "chest_inches",
        "color_hex",
        "mrp_paise",
        "price_paise",
        "gst_rate",
        "hsn_code",
    ]


class MediaInline(TabularInline):
    model = Media
    extra = 4
    fields = ["file", "type", "color_name", "alt_text", "sort_order", "is_primary"]


class ProductCollectionInline(TabularInline):
    model = ProductCollection
    extra = 1
    fields = ["collection", "position"]


@admin.register(Collection)
class CollectionAdmin(ModelAdmin):
    list_display = ["title", "slug", "sort_order", "is_active", "product_count"]
    list_editable = ["sort_order", "is_active"]
    search_fields = ["title", "slug"]
    prepopulated_fields = {"slug": ("title",)}

    def product_count(self, obj):
        return obj.products.count()

    product_count.short_description = "Sarees"


@admin.register(Product)
class ProductAdmin(SimpleHistoryAdmin, ModelAdmin):
    list_display = [
        "title",
        "product_type",
        "weave",
        "region",
        "status",
        "stock_model",
        "price_range_display",
        "weight_g",
        "image_thumbnail",
        "created_at",
    ]
    list_filter = [
        "product_type",
        "status",
        "stock_model",
        "fabric_category",
        "style",
        "neck",
        "sleeve",
        "weave",
        "region",
        "zari_type",
        "silk_mark",
        "handloom_mark",
    ]
    search_fields = ["title", "slug", "short_line", "weave", "region", "motifs"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [VariantInline, MediaInline, ProductCollectionInline]
    actions = ["action_publish", "action_unpublish", "action_duplicate"]

    fieldsets = (
        (
            "Core Identity",
            {"fields": ("product_type", "title", "slug", "short_line", "description", "story")},
        ),
        (
            "Kurti & Ready-to-Wear Attributes",
            {
                "fields": (
                    "fabric_category",
                    "style",
                    "neck",
                    "sleeve",
                    "kurti_length",
                    "size_chart",
                ),
                "classes": ["collapse"],
            },
        ),
        (
            "Weave & Heritage Attributes (Sarees)",
            {
                "fields": (
                    "fabric",
                    "weave",
                    "region",
                    "zari_type",
                    "border",
                    "pallu",
                    "motifs",
                    "occasions",
                    "primary_color",
                    "secondary_color",
                )
            },
        ),
        (
            "Dimensions & Blouse Piece",
            {
                "fields": (
                    "weight_g",
                    "length_m",
                    "width_m",
                    "blouse_included",
                    "blouse_length_m",
                    "care",
                )
            },
        ),
        (
            "Authenticity & Trust Marks",
            {
                "fields": (
                    "silk_mark",
                    "handloom_mark",
                    "gi_tag",
                    "weaver_cluster",
                    "loom_number",
                    "authenticity_certificate",
                )
            },
        ),
        ("Lifecycle & Commercial", {"fields": ("status", "stock_model", "lead_time_days")}),
        ("SEO Meta Tags", {"fields": ("seo_title", "seo_description", "seo_keywords")}),
    )

    def price_range_display(self, obj):
        variants = obj.variants.all()
        if not variants.exists():
            return "No variant"
        prices = [v.price_paise for v in variants]
        min_p = min(prices) / 100.0
        max_p = max(prices) / 100.0
        return f"₹{min_p:,.0f}" if min_p == max_p else f"₹{min_p:,.0f} - ₹{max_p:,.0f}"

    price_range_display.short_description = "Price"

    def image_thumbnail(self, obj):
        primary = obj.media.filter(is_primary=True).first() or obj.media.first()
        if primary and primary.file:
            return format_html(
                '<img src="{}" style="width: 42px; height: 56px; object-fit: cover; border-radius: 4px;" />',
                primary.file.url,
            )
        return "No image"

    image_thumbnail.short_description = "Preview"

    @admin.action(description="Publish selected sarees to LIVE")
    def action_publish(self, request, queryset):
        success = 0
        for product in queryset:
            try:
                product.status = "live"
                product.full_clean()
                product.save()
                success += 1
            except Exception as e:
                self.message_user(
                    request, f"Could not publish '{product.title}': {e}", messages.ERROR
                )
        if success:
            self.message_user(
                request, f"Successfully published {success} saree(s) live.", messages.SUCCESS
            )

    @admin.action(description="Unpublish selected sarees (Set to Draft)")
    def action_unpublish(self, request, queryset):
        count = queryset.update(status="draft")
        self.message_user(request, f"Set {count} product(s) to Draft.", messages.SUCCESS)

    @admin.action(description="Duplicate selected sarees")
    def action_duplicate(self, request, queryset):
        for product in queryset:
            variants = list(product.variants.all())
            product.pk = None
            product.id = None
            product.slug = f"{product.slug}-copy"
            product.title = f"{product.title} (Copy)"
            product.status = "draft"
            product.save()
            for v in variants:
                Inventory.objects.create(
                    variant=Variant.objects.create(
                        product=product,
                        sku=f"{v.sku}-COPY",
                        color_name=v.color_name,
                        color_hex=v.color_hex,
                        mrp_paise=v.mrp_paise,
                        price_paise=v.price_paise,
                        gst_rate=v.gst_rate,
                        hsn_code=v.hsn_code,
                    ),
                    on_hand=1,
                )
        self.message_user(
            request, "Selected saree(s) duplicated as draft copies.", messages.SUCCESS
        )


@admin.register(Variant)
class VariantAdmin(SimpleHistoryAdmin, ImportExportModelAdmin, ModelAdmin):
    resource_class = VariantResource
    list_display = [
        "sku",
        "product",
        "color_name",
        "price_display",
        "mrp_display",
        "gst_rate",
        "hsn_code",
    ]
    search_fields = ["sku", "product__title", "color_name"]
    list_filter = ["gst_rate", "hsn_code"]

    def price_display(self, obj):
        return f"₹{obj.price_in_rupees:,.2f}"

    price_display.short_description = "Selling Price"

    def mrp_display(self, obj):
        return f"₹{obj.mrp_in_rupees:,.2f}"

    mrp_display.short_description = "MRP"
