"""Critical Test Scenario 5:
Reservation expires while paying.
Handles late payment: reclaims piece if still free, or initiates auto-refund if already taken.
"""

import pytest

from apps.inventory.models import Inventory
from apps.inventory.services import reserve_stock
from apps.orders.models import OrderItem, OrderStatus, PaymentStatus
from apps.orders.tasks import release_reservation_task
from apps.payments.models import Payment, PaymentRecordStatus
from apps.payments.services import verify_and_capture_payment
from tests.factories import OrderFactory, VariantFactory


@pytest.mark.django_db(transaction=True)
def test_reservation_expires_piece_still_free_reclaims_and_confirms():
    variant = VariantFactory(price_paise=2800000)
    inv = Inventory.objects.create(variant=variant, on_hand=1, reserved=0)
    order = OrderFactory(
        total=2800000, status=OrderStatus.PENDING_PAYMENT, payment_status=PaymentStatus.UNPAID
    )
    OrderItem.objects.create(
        order=order, variant=variant, sku=variant.sku, qty=1, unit_price=2800000
    )
    reserve_stock(variant_id=str(variant.id), qty=1, order=order)

    # 1. Reservation timeout fires
    release_reservation_task(str(order.id))

    order.refresh_from_db()
    inv.refresh_from_db()
    assert order.status == OrderStatus.EXPIRED
    assert inv.reserved == 0
    assert inv.on_hand == 1  # Piece is back in stock

    # 2. Customer completed payment on gateway sheet just as timer lapsed
    res = verify_and_capture_payment(
        order=order,
        provider_order_id="order_late_pay",
        provider_payment_id="pay_late_123",
        signature="valid_mock_sig",
    )

    # Piece was still available, so order re-reserved and confirmed
    assert res["status"] == "confirmed"
    order.refresh_from_db()
    inv.refresh_from_db()
    assert order.status == OrderStatus.CONFIRMED
    assert inv.on_hand == 0


@pytest.mark.django_db(transaction=True)
def test_reservation_expires_piece_taken_by_another_buyer_auto_refunds():
    variant = VariantFactory(price_paise=2800000)
    inv = Inventory.objects.create(variant=variant, on_hand=1, reserved=0)
    order1 = OrderFactory(
        total=2800000, status=OrderStatus.PENDING_PAYMENT, payment_status=PaymentStatus.UNPAID
    )
    OrderItem.objects.create(
        order=order1, variant=variant, sku=variant.sku, qty=1, unit_price=2800000
    )
    reserve_stock(variant_id=str(variant.id), qty=1, order=order1)

    # Order 1 times out
    release_reservation_task(str(order1.id))
    order1.refresh_from_db()
    assert order1.status == OrderStatus.EXPIRED

    # Order 2 immediately buys the newly freed piece
    order2 = OrderFactory(
        total=2800000, status=OrderStatus.CONFIRMED, payment_status=PaymentStatus.CAPTURED
    )
    OrderItem.objects.create(
        order=order2, variant=variant, sku=variant.sku, qty=1, unit_price=2800000
    )
    inv.on_hand = 0
    inv.reserved = 0
    inv.save()

    # Now Order 1's late payment arrives
    res = verify_and_capture_payment(
        order=order1,
        provider_order_id="order_late_pay_conflict",
        provider_payment_id="pay_late_conflict_999",
        signature="valid_mock_sig",
    )

    assert res["status"] == "auto_refunded"
    payment_rec = Payment.objects.get(provider_payment_id="pay_late_conflict_999")
    assert payment_rec.status == PaymentRecordStatus.REFUNDED
