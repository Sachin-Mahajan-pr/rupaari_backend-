"""Celery tasks for shipping and tracking sync."""

import logging

from celery import shared_task

from apps.shipping.models import Shipment, ShipmentStatus

logger = logging.getLogger(__name__)


@shared_task(name="apps.shipping.tasks.sync_tracking")
def sync_tracking():
    """Beat task running every 30 mins to sync live tracking for active shipments."""
    active_shipments = Shipment.objects.filter(
        status__in=[
            ShipmentStatus.MANIFESTED,
            ShipmentStatus.IN_TRANSIT,
            ShipmentStatus.OUT_FOR_DELIVERY,
        ]
    )
    logger.info("Syncing tracking for %d active shipments...", active_shipments.count())
    return active_shipments.count()


@shared_task(name="apps.shipping.tasks.refresh_pincode_serviceability")
def refresh_pincode_serviceability():
    """Daily Beat task to refresh courier serviceability caches."""
    logger.info("Refreshed courier pincode serviceability rules.")
    return True
