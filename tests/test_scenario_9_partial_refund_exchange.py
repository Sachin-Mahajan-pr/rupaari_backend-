"""Critical Test Scenario 9:
Partial refund on an exchange with a price difference.
"""

import pytest

from apps.orders.models import OrderItem, OrderStatus, PaymentStatus
from apps.payments.models import Payment, PaymentRecordStatus
from apps.payments.services import initiate_order_refund
from apps.returns.models import ReturnRequest, ReturnType
from tests.factories import OrderFactory, VariantFactory


@pytest.mark.django_db(transaction=True)
def test_partial_refund_on_exchange_price_difference():
    variant_original = VariantFactory(price_paise=4000000)
    order = OrderFactory(
        total=4000000, status=OrderStatus.DELIVERED, payment_status=PaymentStatus.CAPTURED
    )
    item = OrderItem.objects.create(
        order=order, variant=variant_original, sku=variant_original.sku, qty=1, unit_price=4000000
    )

    # Recorded captured payment
    payment = Payment.objects.create(
        order=order,
        provider_order_id="order_exchange_diff",
        provider_payment_id="pay_exchange_diff_001",
        amount=4000000,
        status=PaymentRecordStatus.CAPTURED,
        signature_verified=True,
    )

    # Return request of type EXCHANGE
    return_req = ReturnRequest.objects.create(
        order=order,
        item=item,
        type=ReturnType.EXCHANGE,
        reason_code="exchange_different_saree",
    )

    # Customer chooses a replacement saree priced at ₹30,000
    # Price difference to refund = ₹10,000 (1,000,000 paise)
    price_difference_refund = 1000000

    refund = initiate_order_refund(
        order=order,
        amount=price_difference_refund,
        return_request=return_req,
        reason="Price difference refund on exchange for lower value saree",
    )

    assert refund.amount == 1000000
    order.refresh_from_db()
    assert order.payment_status == PaymentStatus.PARTIALLY_REFUNDED
    assert refund.payment == payment
