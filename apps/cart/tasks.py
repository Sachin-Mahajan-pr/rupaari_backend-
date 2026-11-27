"""Celery tasks for bag lifecycle and cleanup."""

import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.cart.models import Bag, BagStatus

logger = logging.getLogger(__name__)


@shared_task(name="apps.cart.tasks.expire_old_bags_and_otps")
def expire_old_bags_and_otps():
    """Nightly Beat task expiring bags inactive for > 30 days."""
    cutoff = timezone.now() - timedelta(days=30)
    count = Bag.objects.filter(status=BagStatus.ACTIVE, updated_at__lte=cutoff).update(
        status=BagStatus.ABANDONED
    )
    logger.info("Marked %d stale bags as abandoned.", count)
    return count
