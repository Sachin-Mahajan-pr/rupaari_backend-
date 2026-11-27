"""Tests for Kurti Catalog, Multi-Size Variants, and Storefront Facets."""
import pytest
from rest_framework import status
from apps.catalog.models import (
    Product, Variant, ProductType, ProductSize, FabricCategory,
    NeckStyle, SleeveType, KurtiLength, ProductStatus, StockModel
)
from apps.inventory.models import Inventory
from apps.returns.models import ReturnRequest, ReturnType, ReturnStatus

@pytest.mark.django_db
def test_kurti_creation_and_variant_sizing(client):
    """Verify Kurti model supports apparel attributes, multi-size variants, and dynamic GST/HSN."""
    kurti = Product.objects.create(
        title="Test Indigo Bagru Print Kurti",
        slug="test-indigo-bagru-print-kurti",
        product_type=ProductType.KURTI,
        short_line="Breezy Bagru print mul cotton kurti",
        description="Authentic artisan print kurti",
        story="Printed by master craftsmen in Bagru",
        fabric="Mul Cotton",
        fabric_category=FabricCategory.COTTON,
        neck=NeckStyle.V_NECK,
        sleeve=SleeveType.THREE_FOURTH,
        kurti_length=KurtiLength.KNEE,
        primary_color="Indigo Blue",
        status=ProductStatus.LIVE,
        stock_model=StockModel.MULTI,
        size_chart={"S": {"bust": 34, "length": 42}, "M": {"bust": 36, "length": 42}}
    )

    # Create Size M variant
    var_m = Variant.objects.create(
        product=kurti,
        sku="TEST-KUR-IND-M",
        color_name="Indigo Blue",
        size="M",
        chest_inches=36,
        mrp_paise=249900,
        price_paise=179900,
    )

    # Verify auto-assigned HSN 6204 and 12% GST (> 1000)
    assert var_m.hsn_code == "6204"
    assert float(var_m.gst_rate) == 12.00

    # Create Inventory
    inv = Inventory.objects.create(variant=var_m, on_hand=8, reserved=0)
    assert inv.available_qty == 8

    # Query via API
    resp = client.get("/api/v1/products?product_type=kurti&size=M")
    assert resp.status_code == status.HTTP_200_OK

    # Query Facets
    facets_resp = client.get("/api/v1/facets")
    assert facets_resp.status_code == status.HTTP_200_OK
    data = facets_resp.json()
    assert "sizes" in data
    assert "necks" in data
    assert "sleeves" in data
    assert "product_types" in data


@pytest.mark.django_db
def test_auto_hex_color_mapping():
    """Verify Variant.save auto-resolves hex code from color_name keywords."""
    kurti = Product.objects.create(
        title="Test Kurti Color Auto Hex",
        slug="test-kurti-color-auto-hex",
        product_type=ProductType.KURTI,
        short_line="Test",
        description="Test",
        story="Test",
        status=ProductStatus.LIVE,
    )
    var1 = Variant.objects.create(
        product=kurti,
        sku="TEST-KUR-IND-HEX",
        color_name="Indigo Blue",
        mrp_paise=199900,
        price_paise=149900,
    )
    assert var1.color_hex == "#1A365D"

    var2 = Variant.objects.create(
        product=kurti,
        sku="TEST-KUR-EME-HEX",
        color_name="Emerald Green",
        mrp_paise=199900,
        price_paise=149900,
    )
    assert var2.color_hex == "#0F5132"


@pytest.mark.django_db
def test_dynamic_color_filtered_thumbnail_and_media_by_color(client):
    """Verify that filtering by color dynamically changes card thumbnail and PDP returns media_by_color."""
    from apps.catalog.models import Media
    from django.core.files.uploadedfile import SimpleUploadedFile

    saree = Product.objects.create(
        title="Kanjivaram Multi-Color Silk Saree",
        slug="kanjivaram-multi-color-silk-saree",
        product_type=ProductType.SAREE,
        short_line="Multi-color silk saree",
        description="Desc",
        story="Story",
        primary_color="Crimson Red",
        status=ProductStatus.LIVE,
    )
    dummy_img = SimpleUploadedFile("red.jpg", b"file_content", content_type="image/jpeg")
    dummy_blue = SimpleUploadedFile("blue.jpg", b"file_content", content_type="image/jpeg")

    media_red = Media.objects.create(
        product=saree,
        file=dummy_img,
        type="image",
        color_name="Red",
        alt_text="Red saree view",
        sort_order=1,
        is_primary=True,
    )
    media_blue = Media.objects.create(
        product=saree,
        file=dummy_blue,
        type="image",
        color_name="Blue",
        alt_text="Blue saree view",
        sort_order=2,
        is_primary=False,
    )

    # 1. Without filter: card returns default (Red)
    resp_default = client.get("/api/v1/products")
    assert resp_default.status_code == status.HTTP_200_OK
    items = resp_default.json().get("results", resp_default.json())
    matched_item = next((it for it in items if it["slug"] == saree.slug), None)
    assert matched_item is not None
    assert "red" in matched_item["primary_image"]["url"].lower()

    # 2. With filter ?color=Blue: card dynamically returns Blue image!
    resp_blue = client.get("/api/v1/products?color=Blue")
    assert resp_blue.status_code == status.HTTP_200_OK
    blue_items = resp_blue.json().get("results", resp_blue.json())
    matched_blue = next((it for it in blue_items if it["slug"] == saree.slug), None)
    assert matched_blue is not None
    assert "blue" in matched_blue["primary_image"]["url"].lower()
    assert matched_blue["primary_image"]["color"] == "Blue"

    # 3. PDP detail endpoint returns media_by_color
    pdp_resp = client.get(f"/api/v1/products/{saree.slug}")
    assert pdp_resp.status_code == status.HTTP_200_OK
    pdp_data = pdp_resp.json()
    assert "media_by_color" in pdp_data
    assert "Red" in pdp_data["media_by_color"]
    assert "Blue" in pdp_data["media_by_color"]
    assert len(pdp_data["media_by_color"]["Blue"]) == 1
    assert pdp_data["media_by_color"]["Blue"][0]["color_name"] == "Blue"
