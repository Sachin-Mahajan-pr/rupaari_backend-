"""Critical Test Scenario 8:
Courier marks delivery failed and later re-attempts (delivery retry loop).
"""

import pytest

from apps.orders.models import OrderStatus
from apps.orders.services import transition_order_status
from tests.factories import OrderFactory


@pytest.mark.django_db(transaction=True)
def test_courier_delivery_failed_then_reattempt_and_delivered():
    order = OrderFactory(status=OrderStatus.SHIPPED)

    # 1. Out for delivery
    transition_order_status(
        order=order, to_status=OrderStatus.OUT_FOR_DELIVERY, actor_type="courier"
    )
    assert order.status == OrderStatus.OUT_FOR_DELIVERY

    # 2. First attempt failed (e.g. Customer premises closed)
    transition_order_status(
        order=order,
        to_status=OrderStatus.DELIVERY_FAILED,
        actor_type="courier",
        payload={"reason": "Customer premises closed / Phone unreachable"},
    )
    assert order.status == OrderStatus.DELIVERY_FAILED

    # 3. Next day re-attempt: back to Out for Delivery
    transition_order_status(
        order=order,
        to_status=OrderStatus.OUT_FOR_DELIVERY,
        actor_type="courier",
        payload={"attempt": 2},
    )
    assert order.status == OrderStatus.OUT_FOR_DELIVERY

    # 4. Successfully delivered on 2nd attempt!
    transition_order_status(
        order=order,
        to_status=OrderStatus.DELIVERED,
        actor_type="courier",
    )
    assert order.status == OrderStatus.DELIVERED

    # Verify event audit trail
    events = list(order.events.values_list("to_status", flat=True))
    assert OrderStatus.DELIVERY_FAILED in events
    assert OrderStatus.DELIVERED in events
