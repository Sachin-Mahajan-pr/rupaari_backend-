"""Comprehensive tests for 100% of Order State Machine transitions."""
import pytest

from apps.core.exceptions import OrderStateTransitionError
from apps.orders.models import OrderStatus
from apps.orders.services import ORDER_TRANSITIONS, transition_order_status
from tests.factories import OrderFactory


@pytest.mark.django_db(transaction=True)
def test_all_legal_transitions_succeed():
    """Iterates through every single transition specified in the single transition table."""
    for from_state, legal_next_states in ORDER_TRANSITIONS.items():
        for to_state in legal_next_states:
            order = OrderFactory(status=from_state)
            updated_order = transition_order_status(
                order=order,
                to_status=to_state,
                actor_type="test",
                actor="test_runner",
            )
            assert updated_order.status == to_state
            # Check event was written
            assert order.events.filter(from_status=from_state, to_status=to_state).exists()


@pytest.mark.django_db(transaction=True)
def test_illegal_transitions_raise_error():
    """Tests that disallowed jumps raise OrderStateTransitionError."""
    # Draft directly to Delivered is strictly illegal
    order = OrderFactory(status=OrderStatus.DRAFT)
    with pytest.raises(OrderStateTransitionError):
        transition_order_status(order=order, to_status=OrderStatus.DELIVERED)

    # Shipped directly to Confirmed is backwards and illegal
    order_shipped = OrderFactory(status=OrderStatus.SHIPPED)
    with pytest.raises(OrderStateTransitionError):
        transition_order_status(order=order_shipped, to_status=OrderStatus.CONFIRMED)

    # Cancelled cannot transition anywhere (terminal state)
    order_cancelled = OrderFactory(status=OrderStatus.CANCELLED)
    with pytest.raises(OrderStateTransitionError):
        transition_order_status(order=order_cancelled, to_status=OrderStatus.PACKED)

