"""Regression tests for critical security and business-logic fixes."""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.cart.services import add_item_to_bag, get_or_create_bag
from apps.inventory.models import Inventory
from apps.inventory.services import reserve_stock
from apps.orders.models import OrderEvent, OrderItem, OrderStatus, PaymentStatus
from apps.orders.services import transition_order_status
from apps.returns.services import create_return_request
from apps.shipping.models import Shipment, ShipmentStatus
from tests.factories import OrderFactory, UserFactory, VariantFactory


@pytest.mark.django_db(transaction=True)
def test_cancelling_confirmed_order_restores_one_of_one_stock():
    """Cancelling a CONFIRMED order must restore on_hand back to 1."""
    variant = VariantFactory(price_paise=2800000)
    inv = Inventory.objects.create(variant=variant, on_hand=1, reserved=0)
    order = OrderFactory(
        status=OrderStatus.PENDING_PAYMENT, payment_status=PaymentStatus.UNPAID, total=2800000
    )
    OrderItem.objects.create(
        order=order, variant=variant, sku=variant.sku, qty=1, unit_price=2800000
    )
    reserve_stock(variant_id=str(variant.id), qty=1, order=order)

    # Confirm order -> commits sale (on_hand=0, reserved=0)
    transition_order_status(
        order=order, to_status=OrderStatus.CONFIRMED, actor_type="system", actor="test"
    )
    inv.refresh_from_db()
    assert inv.on_hand == 0
    assert inv.reserved == 0

    # Cancel confirmed order -> must restock on_hand back to 1
    transition_order_status(
        order=order, to_status=OrderStatus.CANCELLED, actor_type="customer", actor="test"
    )
    inv.refresh_from_db()
    assert inv.on_hand == 1
    assert inv.reserved == 0


@pytest.mark.django_db(transaction=True)
def test_cart_item_idor_prevented():
    """A different guest/user must NOT be able to PATCH or DELETE another shopper's bag item."""
    client = APIClient()
    variant = VariantFactory(price_paise=1500000)
    Inventory.objects.create(variant=variant, on_hand=5, reserved=0)

    bag_a = get_or_create_bag(guest_token="victim_guest_token")
    item_a = add_item_to_bag(bag=bag_a, variant_id=str(variant.id), qty=1)

    # Attacker tries to delete victim's bag item using a different guest token
    resp_del = client.delete(
        f"/api/v1/bag/items/{item_a.id}",
        HTTP_X_GUEST_TOKEN="attacker_guest_token",
    )
    assert resp_del.status_code == status.HTTP_404_NOT_FOUND

    # Attacker tries to patch victim's bag item
    resp_patch = client.patch(
        f"/api/v1/bag/items/{item_a.id}",
        {"qty": 3},
        format="json",
        HTTP_X_GUEST_TOKEN="attacker_guest_token",
    )
    assert resp_patch.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db(transaction=True)
def test_order_track_rejects_partial_phone_substring():
    """Guest order tracking must reject partial phone substrings like '+91' or '9'."""
    client = APIClient()
    order = OrderFactory(guest_phone="+919840555666", guest_email="meera@example.com")

    # Partial substring bypass attempt -> must return 403
    resp_partial = client.get(
        f"/api/v1/orders/track?order_no={order.order_no}&phone_or_email=%2B91"
    )
    assert resp_partial.status_code == status.HTTP_403_FORBIDDEN

    resp_digit = client.get(f"/api/v1/orders/track?order_no={order.order_no}&phone_or_email=9")
    assert resp_digit.status_code == status.HTTP_403_FORBIDDEN

    # Full 10-digit phone -> must return 200
    resp_ok = client.get(
        f"/api/v1/orders/track?order_no={order.order_no}&phone_or_email=9840555666"
    )
    assert resp_ok.status_code == status.HTTP_200_OK


@pytest.mark.django_db(transaction=True)
def test_shipping_webhook_undelivered_does_not_mark_delivered():
    """Courier webhook status 'Undelivered' must transition to delivery_failed, NOT delivered."""
    client = APIClient()
    order = OrderFactory(status=OrderStatus.OUT_FOR_DELIVERY)
    Shipment.objects.create(
        order=order,
        courier="Shiprocket",
        awb="AWB-UNDELIVERED-TEST",
        status=ShipmentStatus.OUT_FOR_DELIVERY,
    )

    resp = client.post(
        "/api/v1/webhooks/shipping",
        {"awb": "AWB-UNDELIVERED-TEST", "current_status": "Undelivered - Customer unavailable"},
        format="json",
    )
    assert resp.status_code == status.HTTP_200_OK
    order.refresh_from_db()
    assert order.status == OrderStatus.DELIVERY_FAILED


@pytest.mark.django_db(transaction=True)
def test_return_window_measured_from_delivery_not_placement():
    """An order placed 12 days ago but delivered 2 days ago MUST still be eligible for 7-day return."""
    user = UserFactory()
    variant = VariantFactory(price_paise=2000000)
    order = OrderFactory(
        user=user,
        status=OrderStatus.DELIVERED,
        placed_at=timezone.now() - timedelta(days=12),
    )
    item = OrderItem.objects.create(
        order=order, variant=variant, sku=variant.sku, qty=1, unit_price=2000000
    )

    # Create DELIVERED event 2 days ago
    ev = OrderEvent.objects.create(
        order=order,
        type="status_changed",
        from_status=OrderStatus.OUT_FOR_DELIVERY,
        to_status=OrderStatus.DELIVERED,
        actor_type="courier",
        actor="webhook",
    )
    OrderEvent.objects.filter(pk=ev.pk).update(created_at=timezone.now() - timedelta(days=2))

    ret = create_return_request(
        order_id=str(order.id),
        item_id=str(item.id),
        reason_code="color_variation",
        user=user,
    )
    assert ret.id is not None
    order.refresh_from_db()
    assert order.status == OrderStatus.RETURN_REQUESTED
