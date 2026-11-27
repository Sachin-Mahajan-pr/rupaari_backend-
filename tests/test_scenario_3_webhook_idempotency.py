"""Critical Test Scenario 3:
Webhook delivered twice or out of order -> idempotent no-op, stock not double deducted.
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
def test_webhook_delivered_twice_is_idempotent():
    variant = VariantFactory(price_paise=2500000)
    inv = Inventory.objects.create(variant=variant, on_hand=1, reserved=0)
    order = OrderFactory(
        total=2500000, status=OrderStatus.PENDING_PAYMENT, payment_status=PaymentStatus.UNPAID
    )
    OrderItem.objects.create(
        order=order, variant=variant, sku=variant.sku, qty=1, unit_price=2500000
    )
    reserve_stock(variant_id=str(variant.id), qty=1, order=order)

    provider_order_id = "order_mock_dup_test"
    provider_payment_id = "pay_mock_dup_test"

    Payment.objects.create(
        order=order,
        provider_order_id=provider_order_id,
        amount=order.total,
        status=PaymentRecordStatus.CREATED,
    )

    webhook_payload = json.dumps(
        {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": provider_payment_id,
                        "order_id": provider_order_id,
                        "amount": 2500000,
                        "currency": "INR",
                        "status": "captured",
                        "method": "netbanking",
                    }
                }
            },
        }
    ).encode("utf-8")

    # First delivery
    res1 = process_razorpay_webhook_payload(
        payload_bytes=webhook_payload, signature="mock_valid_webhook_signature"
    )
    assert res1["status"] == "confirmed"

    inv.refresh_from_db()
    assert inv.on_hand == 0
    assert inv.reserved == 0

    # Second delivery (Duplicate webhook retry)
    res2 = process_razorpay_webhook_payload(
        payload_bytes=webhook_payload, signature="mock_valid_webhook_signature"
    )
    assert res2["status"] == "already_confirmed"

    # Inventory must remain exactly 0 (no negative stock or double deduction)
    inv.refresh_from_db()
    assert inv.on_hand == 0
    assert inv.reserved == 0


@pytest.mark.django_db(transaction=True)
def test_production_webhook_rejects_mock_signature_and_confirms_hmac(settings):
    """In production mode (PAYMENTS_SANDBOX_MODE=False):
    1. Forged 'mock_valid_webhook_signature' MUST be rejected with ValueError.
    2. A valid HMAC-SHA256 webhook signature MUST confirm the order without failing
       on checkout-modal signature verification.
    """
    import hashlib
    import hmac

    settings.PAYMENTS_SANDBOX_MODE = False
    settings.RAZORPAY_WEBHOOK_SECRET = "prod_webhook_secret_key_test"

    variant = VariantFactory(price_paise=1800000)
    inv = Inventory.objects.create(variant=variant, on_hand=1, reserved=0)
    order = OrderFactory(
        total=1800000, status=OrderStatus.PENDING_PAYMENT, payment_status=PaymentStatus.UNPAID
    )
    OrderItem.objects.create(
        order=order, variant=variant, sku=variant.sku, qty=1, unit_price=1800000
    )
    reserve_stock(variant_id=str(variant.id), qty=1, order=order)

    provider_order_id = "order_prod_hmac_test"
    provider_payment_id = "pay_prod_hmac_test"

    Payment.objects.create(
        order=order,
        provider_order_id=provider_order_id,
        amount=order.total,
        status=PaymentRecordStatus.CREATED,
    )

    webhook_payload = json.dumps(
        {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": provider_payment_id,
                        "order_id": provider_order_id,
                        "amount": 1800000,
                        "currency": "INR",
                        "status": "captured",
                        "method": "upi",
                    }
                }
            },
        }
    ).encode("utf-8")

    # 1. Mock bypass signature must be strictly rejected in production mode
    with pytest.raises(ValueError, match="Invalid Razorpay webhook signature"):
        process_razorpay_webhook_payload(
            payload_bytes=webhook_payload, signature="mock_valid_webhook_signature"
        )

    # 2. Genuine HMAC-SHA256 signed webhook must confirm the order cleanly
    valid_hmac = hmac.new(
        settings.RAZORPAY_WEBHOOK_SECRET.encode(),
        webhook_payload,
        hashlib.sha256,
    ).hexdigest()
    res = process_razorpay_webhook_payload(payload_bytes=webhook_payload, signature=valid_hmac)
    assert res["status"] == "confirmed"

    order.refresh_from_db()
    assert order.status == OrderStatus.CONFIRMED
    assert order.payment_status == PaymentStatus.CAPTURED
    inv.refresh_from_db()
    assert inv.on_hand == 0
    assert inv.reserved == 0
