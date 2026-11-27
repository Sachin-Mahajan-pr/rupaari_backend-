"""API integration tests for Storefront endpoints."""

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.catalog.models import Media, Product, ProductStatus, Variant
from apps.inventory.models import Inventory


@pytest.mark.django_db
def test_health_check_endpoint():
    client = APIClient()
    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    assert response.data["status"] == "healthy"
    assert response.data["database"] == "ok"


@pytest.mark.django_db
def test_auth_otp_request_and_verify():
    from django.core.cache import cache

    cache.clear()
    client = APIClient()
    phone = "+919840112233"

    # Request OTP
    req_resp = client.post("/api/v1/auth/otp/request", {"phone": phone})
    assert req_resp.status_code == status.HTTP_200_OK
    assert req_resp.data["status"] == "sent"
    otp_code = req_resp.data.get("debug_otp", "123456")

    # Verify OTP
    verify_resp = client.post("/api/v1/auth/otp/verify", {"phone": phone, "otp": otp_code})
    assert verify_resp.status_code == status.HTTP_200_OK
    assert verify_resp.data["status"] == "success"
    assert "access" in verify_resp.data
    assert "refresh" in verify_resp.data
    # Cookies attached
    assert "access_token" in verify_resp.cookies

    # Refresh JWT token
    refresh_resp = client.post(
        "/api/v1/auth/token/refresh", {"refresh": verify_resp.data["refresh"]}
    )
    assert refresh_resp.status_code == status.HTTP_200_OK
    assert "access" in refresh_resp.data
    assert "refresh" in refresh_resp.data


@pytest.mark.django_db
def test_catalog_browse_and_facets():
    client = APIClient()
    # Create product and variant
    prod = Product.objects.create(
        title="Kanjivaram Saree Test",
        slug="kanjivaram-saree-test",
        short_line="A test saree",
        description="Desc",
        story="Story",
        weave="Kanjivaram Korvai",
        region="Kanchipuram",
        primary_color="Maroon",
        weight_g=800,
        status=ProductStatus.LIVE,
    )
    var = Variant.objects.create(
        product=prod,
        sku="TEST-SKU-001",
        color_name="Maroon",
        mrp_paise=4000000,
        price_paise=3500000,
    )
    Inventory.objects.create(variant=var, on_hand=1)
    for i in range(4):
        Media.objects.create(product=prod, alt_text=f"Media {i}", sort_order=i, is_primary=(i == 0))

    # Test GET products list
    resp = client.get("/api/v1/products")
    assert resp.status_code == status.HTTP_200_OK
    assert resp.data["count"] >= 1

    # Test GET product detail by slug
    detail_resp = client.get(f"/api/v1/products/{prod.slug}")
    assert detail_resp.status_code == status.HTTP_200_OK
    assert detail_resp.data["title"] == prod.title

    # Test GET facets
    facets_resp = client.get("/api/v1/facets")
    assert facets_resp.status_code == status.HTTP_200_OK
    assert "weaves" in facets_resp.data
    assert "colors" in facets_resp.data


@pytest.mark.django_db
def test_search_and_suggest_endpoints():
    client = APIClient()
    prod = Product.objects.create(
        title="Royal Kanjivaram Brocade",
        slug="royal-kanjivaram-brocade",
        short_line="Test",
        description="Silk saree",
        story="Temple weave",
        weave="Kanjivaram Korvai",
        region="Kanchipuram",
        primary_color="Ruby Red",
        weight_g=820,
        status=ProductStatus.LIVE,
    )
    var = Variant.objects.create(
        product=prod,
        sku="SKU-SRCH-1",
        color_name="Ruby Red",
        mrp_paise=4000000,
        price_paise=3500000,
    )
    Inventory.objects.create(variant=var, on_hand=1)

    # Search with synonym "Kanchipuram"
    resp = client.get("/api/v1/search/?q=Kanchipuram")
    assert resp.status_code == status.HTTP_200_OK
    assert resp.data["count"] >= 1

    # Autocomplete suggestion
    suggest_resp = client.get("/api/v1/search/suggest?q=Kanj")
    assert suggest_resp.status_code == status.HTTP_200_OK
    assert len(suggest_resp.data["suggestions"]) >= 1


@pytest.mark.django_db
def test_bag_operations_and_delivery_check():
    client = APIClient()
    prod = Product.objects.create(
        title="Mysore Crepe Silk",
        slug="mysore-crepe-silk",
        short_line="Test",
        description="Crepe",
        story="Mysore",
        weave="Mysore Silk",
        region="Mysore",
        primary_color="Blue",
        weight_g=500,
        status=ProductStatus.LIVE,
    )
    var = Variant.objects.create(
        product=prod, sku="SKU-MYS-BAG", color_name="Blue", mrp_paise=2000000, price_paise=1800000
    )
    Inventory.objects.create(variant=var, on_hand=3)

    # Add item to bag
    add_resp = client.post(
        "/api/v1/bag/items", {"variant_id": str(var.id), "qty": 1, "gift_wrap": True}
    )
    assert add_resp.status_code == status.HTTP_201_CREATED
    assert len(add_resp.data["items"]) == 1

    # Check delivery
    deliv_resp = client.get("/api/v1/delivery/check?pincode=600001")
    assert deliv_resp.status_code == status.HTTP_200_OK
    assert deliv_resp.data["serviceable"] is True


@pytest.mark.django_db
def test_wagtail_headless_cms_endpoints():
    client = APIClient()
    from wagtail.models import Locale, Page, Site

    from apps.content.models import HomePage, JournalIndexPage, JournalPostPage, StoryPage

    locale, _ = Locale.objects.get_or_create(language_code="en")
    root = Page.get_first_root_node()
    if not root:
        root = Page.add_root(title="Root", slug="root", locale=locale)

    home = HomePage.objects.filter(slug="home-test").first()
    if not home:
        home = HomePage(
            title="RUPAARI Home",
            slug="home-test",
            hero_headline="Rediscover Yourself.",
            hero_tagline="Handcrafted South Indian Silk Sarees",
            hero_cta_text="Explore Sarees",
            hero_cta_link="/collections/kanjivaram-heritage",
            locale=locale,
        )
        root.add_child(instance=home)
        home.save_revision().publish()

    site = Site.objects.filter(is_default_site=True).first()
    if not site:
        Site.objects.create(hostname="localhost", port=8000, root_page=home, is_default_site=True)
    elif site.root_page != home:
        site.root_page = home
        site.save()

    story = StoryPage.objects.filter(slug="our-story").first()
    if not story:
        story = StoryPage(
            title="Our Story",
            slug="our-story",
            subtitle="Where Heritage Meets the Modern Woman",
            body="<p>Test story body</p>",
        )
        home.add_child(instance=story)
        story.save_revision().publish()

    j_index = JournalIndexPage.objects.filter(slug="journal").first()
    if not j_index:
        j_index = JournalIndexPage(
            title="Stories Beyond the Saree",
            slug="journal",
            intro="Editorial notes",
        )
        home.add_child(instance=j_index)
        j_index.save_revision().publish()

    post = JournalPostPage.objects.filter(slug="legend-of-kanchipuram").first()
    if not post:
        post = JournalPostPage(
            title="The Living Legend of Kanchipuram Korvai",
            slug="legend-of-kanchipuram",
            author_name="Editorial Team",
            reading_time_minutes=5,
            excerpt="Test excerpt",
            body="<p>Korvai weaving description</p>",
        )
        j_index.add_child(instance=post)
        post.save_revision().publish()

    # 1. Test Home content (default image media type)
    h_resp = client.get("/api/v1/content/home")
    assert h_resp.status_code == status.HTTP_200_OK
    assert h_resp.data["hero"]["headline"] == "Rediscover Yourself."
    assert h_resp.data["hero"]["video_url"] is None
    assert h_resp.data["hero"]["media_type"] == "image"

    # Test with hero video url and video media type (strictly mutually exclusive)
    home.hero_media_type = "video"
    home.hero_video_url = "https://cdn.rupaari.com/videos/hero_drape_loop.mp4"
    home.save_revision().publish()
    h_resp2 = client.get("/api/v1/content/home")
    assert h_resp2.data["hero"]["video_url"] == "https://cdn.rupaari.com/videos/hero_drape_loop.mp4"
    assert h_resp2.data["hero"]["media_type"] == "video"
    assert h_resp2.data["hero"]["media_url"] == "https://cdn.rupaari.com/videos/hero_drape_loop.mp4"
    assert h_resp2.data["hero"]["image"] is None

    # 2. Test Story detail
    s_resp = client.get("/api/v1/content/pages/our-story")
    assert s_resp.status_code == status.HTTP_200_OK
    assert s_resp.data["title"] == "Our Story"

    # 3. Test Journal list & detail
    j_resp = client.get("/api/v1/content/journal")
    assert j_resp.status_code == status.HTTP_200_OK
    assert len(j_resp.data) >= 1

    post_resp = client.get("/api/v1/content/journal/legend-of-kanchipuram")
    assert post_resp.status_code == status.HTTP_200_OK
    assert post_resp.data["title"] == "The Living Legend of Kanchipuram Korvai"
