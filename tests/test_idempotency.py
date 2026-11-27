"""Tests for Idempotency-Key enforcement and replay prevention."""

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.cart.services import add_item_to_bag, get_or_create_bag
from apps.catalog.models import Product, ProductStatus, Variant
from apps.inventory.models import Inventory


@pytest.mark.django_db(transaction=True)
def test_idempotency_key_replay_and_hash_mismatch():
    client = APIClient()
    prod = Product.objects.create(
        title="Idempotency Saree",
        slug="idempotency-saree",
        short_line="Test",
        description="Desc",
        story="Story",
        weave="Kanjivaram",
        region="Kanchipuram",
        primary_color="Red",
        weight_g=800,
        status=ProductStatus.LIVE,
    )
    var = Variant.objects.create(
        product=prod, sku="IDEM-SKU-1", color_name="Red", mrp_paise=4000000, price_paise=3500000
    )
    Inventory.objects.create(variant=var, on_hand=5, reserved=0)

    # 1. Setup bag
    bag = get_or_create_bag(guest_token="guest_idem_token")
    add_item_to_bag(bag=bag, variant_id=str(var.id), qty=1)

    headers = {
        "HTTP_IDEMPOTENCY_KEY": "test-key-uuid-12345",
        "HTTP_X_GUEST_TOKEN": "guest_idem_token",
    }
    payload = {
        "shipping_address": {
            "name": "Ananya",
            "phone": "+919840123456",
            "line1": "Temple Road",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "pincode": "600001",
        }
    }

    # 2. First checkout request
    resp1 = client.post("/api/v1/checkout/start", payload, format="json", **headers)
    assert resp1.status_code == status.HTTP_201_CREATED
    order_no_1 = resp1.data["order_no"]

    # 3. Second identical checkout request with SAME Idempotency-Key
    resp2 = client.post("/api/v1/checkout/start", payload, format="json", **headers)
    assert resp2.status_code == status.HTTP_201_CREATED
    assert resp2.data["order_no"] == order_no_1  # Exact replay, no duplicate order created

    # 4. Third request with SAME Idempotency-Key but MODIFIED payload
    modified_payload = {
        "shipping_address": {
            "name": "Ananya",
            "phone": "+919840123456",
            "line1": "DIFFERENT ADDRESS ROAD",
            "city": "Madurai",
            "state": "Tamil Nadu",
            "pincode": "625001",
        }
    }
    resp3 = client.post("/api/v1/checkout/start", modified_payload, format="json", **headers)
    assert resp3.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert resp3.data["code"] == "idempotency_conflict"
