"""Critical Test Scenario 2:
Payment succeeds but browser closes before redirect -> webhook still confirms order.
"""

import json

import pytest

from apps.inventory.models import Inventory
from apps.inventory.services import reserve_stock
from apps.orders.models import OrderItem, OrderStatus, PaymentStatus
from apps.payments.models import Payment, PaymentRecordStatus
from apps.payments.services import process_razorpay_webhook_payload
from tests.factories import OrderFactory, VariantFactory


@pytest.mark.django_db(transaction=True)
def test_payment_succeeds_browser_closes_webhook_confirms():
    # 1. Setup order in PENDING_PAYMENT status with reserved stock
    variant = VariantFactory(price_paise=3500000)
    inv = Inventory.objects.create(variant=variant, on_hand=1, reserved=0)
    order = OrderFactory(
        total=3500000, status=OrderStatus.PENDING_PAYMENT, payment_status=PaymentStatus.UNPAID
    )
    OrderItem.objects.create(
        order=order, variant=variant, sku=variant.sku, qty=1, unit_price=3500000
    )

    reserve_stock(variant_id=str(variant.id), qty=1, order=order)
    inv.refresh_from_db()
    assert inv.reserved == 1

    # Gateway order record exists
    provider_order_id = "order_mock_test_123"
    Payment.objects.create(
        order=order,
        provider_order_id=provider_order_id,
        amount=order.total,
        status=PaymentRecordStatus.CREATED,
    )

    # 2. Browser closes! Webhook delivers 'payment.captured'
    webhook_payload = json.dumps(
        {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_mock_webhook_999",
                        "order_id": provider_order_id,
                        "amount": 3500000,
                        "currency": "INR",
                        "status": "captured",
                        "method": "upi",
                    }
                }
            },
        }
    ).encode("utf-8")

    result = process_razorpay_webhook_payload(
        payload_bytes=webhook_payload,
        signature="mock_valid_webhook_signature",
    )

    # 3. Assertions
    assert result["status"] == "confirmed"

    order.refresh_from_db()
    inv.refresh_from_db()

    assert order.status == OrderStatus.CONFIRMED
    assert order.payment_status == PaymentStatus.CAPTURED
    assert inv.on_hand == 0
    assert inv.reserved == 0
