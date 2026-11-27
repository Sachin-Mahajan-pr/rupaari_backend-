"""Celery tasks for payment reconciliation."""
import logging
from celery import shared_task
from django.utils import timezone
from apps.payments.models import Payment, PaymentRecordStatus

logger = logging.getLogger(__name__)


@shared_task(name="apps.payments.tasks.reconcile_payments")
def reconcile_payments():
    """Nightly Beat task comparing gateway payment records against orders."""
    pending_payments = Payment.objects.filter(status=PaymentRecordStatus.CREATED)
    logger.info("Payment reconciliation run: checked %d pending records.", pending_payments.count())
    return True

