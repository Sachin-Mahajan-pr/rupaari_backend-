"""Critical Test Scenario 4:
Payment fails and the customer retries with another method.
"""

import pytest

from apps.inventory.models import Inventory
from apps.inventory.services import reserve_stock
from apps.orders.models import OrderItem, OrderStatus, PaymentStatus
from apps.payments.models import Payment, PaymentRecordStatus
from apps.payments.services import verify_and_capture_payment
from tests.factories import OrderFactory, VariantFactory


@pytest.mark.django_db(transaction=True)
def test_payment_fails_then_customer_retries_and_succeeds():
    variant = VariantFactory(price_paise=1500000)
    inv = Inventory.objects.create(variant=variant, on_hand=1, reserved=0)
    order = OrderFactory(
        total=1500000, status=OrderStatus.PENDING_PAYMENT, payment_status=PaymentStatus.UNPAID
    )
    OrderItem.objects.create(
        order=order, variant=variant, sku=variant.sku, qty=1, unit_price=1500000
    )
    reserve_stock(variant_id=str(variant.id), qty=1, order=order)

    provider_order_id = "order_mock_retry"
    Payment.objects.create(
        order=order,
        provider_order_id=provider_order_id,
        amount=order.total,
        status=PaymentRecordStatus.CREATED,
    )

    # 1. First attempt fails due to invalid signature / card decline
    with pytest.raises(ValueError, match="Cryptographic payment signature verification failed"):
        verify_and_capture_payment(
            order=order,
            provider_order_id=provider_order_id,
            provider_payment_id="pay_failed_card",
            signature="bad_signature",
            method="card",
        )

    order.refresh_from_db()
    # Order remains pending with reserved stock intact so customer can retry
    assert order.status == OrderStatus.PENDING_PAYMENT
    inv.refresh_from_db()
    assert inv.reserved == 1

    # 2. Customer retries with UPI and valid signature
    success_result = verify_and_capture_payment(
        order=order,
        provider_order_id=provider_order_id,
        provider_payment_id="pay_success_upi",
        signature="valid_mock_sig",
        method="upi",
    )

    assert success_result["status"] == "confirmed"
    order.refresh_from_db()
    inv.refresh_from_db()

    assert order.status == OrderStatus.CONFIRMED
    assert order.payment_status == PaymentStatus.CAPTURED
    assert inv.on_hand == 0
    assert inv.reserved == 0
