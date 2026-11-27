"""Celery tasks for Orders, Reservation Expiry, and Invoices."""

import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.core.models import SiteSettings
from apps.orders.models import Order, OrderStatus
from apps.orders.services import transition_order_status

logger = logging.getLogger(__name__)


@shared_task(name="apps.orders.tasks.release_reservation_task", bind=True, max_retries=3)
def release_reservation_task(self, order_id: str):
    """Delayed task executing 15 minutes after checkout start.

    If order is still Draft/Pending Payment, transitions to EXPIRED and unlocks stock.
    """
    try:
        order = Order.objects.get(id=order_id)
        if order.status in (OrderStatus.DRAFT, OrderStatus.PENDING_PAYMENT):
            logger.info(
                "Reservation expired for order %s. Releasing reserved stock.", order.order_no
            )
            transition_order_status(
                order=order,
                to_status=OrderStatus.EXPIRED,
                actor_type="system",
                actor="reservation_timeout",
                payload={"reason": "15-minute checkout reservation expired"},
            )
    except Order.DoesNotExist:
        logger.warning("Order %s not found for reservation release.", order_id)
    except Exception as exc:
        logger.exception("Error releasing reservation for order %s: %s", order_id, exc)
        raise self.retry(exc=exc, countdown=30) from exc


@shared_task(name="apps.orders.tasks.close_orders_after_return_window")
def close_orders_after_return_window():
    """Nightly Beat task: transitions Delivered orders to Closed once return window elapsed."""
    site_settings = SiteSettings.get_settings()
    cutoff = timezone.now() - timedelta(days=site_settings.return_window_days)

    delivered_orders = Order.objects.filter(
        status=OrderStatus.DELIVERED,
        updated_at__lte=cutoff,
    )
    count = 0
    for ord in delivered_orders:
        try:
            transition_order_status(
                order=ord,
                to_status=OrderStatus.CLOSED,
                actor_type="system",
                actor="return_window_scheduler",
            )
            count += 1
        except Exception as e:
            logger.error("Error closing order %s: %s", ord.order_no, e)

    logger.info("Closed %d order(s) past return window.", count)
    return count
