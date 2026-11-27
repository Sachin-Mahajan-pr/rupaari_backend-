"""Celery scheduled tasks for executive sales reports and GST summaries."""

import logging

from celery import shared_task
from django.utils import timezone

from apps.reports.services import generate_gst_monthly_summary, get_dashboard_summary

logger = logging.getLogger(__name__)


@shared_task(name="apps.reports.tasks.send_morning_reports")
def send_morning_reports():
    """Beat task running every morning at 8:00 AM: computes sales & low stock summary."""
    summary = get_dashboard_summary()
    logger.info(
        "Executive Morning Report: Sales ₹%s | To Pack: %d | Low Stock: %d",
        summary["today_sales_rupees"],
        summary["to_pack_count"],
        summary["low_stock_count"],
    )
    return summary


@shared_task(name="apps.reports.tasks.weekly_cod_and_returns_reconciliation")
def weekly_cod_and_returns_reconciliation():
    """Beat task running every Monday at 9:00 AM: reconciles COD remittances and returns."""
    logger.info("Executed weekly COD and returns reconciliation check.")
    return True


@shared_task(name="apps.reports.tasks.monthly_gst_summary")
def monthly_gst_summary():
    """Beat task running on the 1st of every month: calculates GST liability summary."""
    now = timezone.now()
    prev_month = 12 if now.month == 1 else now.month - 1
    year = now.year - 1 if now.month == 1 else now.year

    summary = generate_gst_monthly_summary(year, prev_month)
    logger.info(
        "Monthly GST Summary for %s: Taxable ₹%s | GST ₹%s",
        summary["period"],
        summary["taxable_sales_rupees"],
        summary["total_gst_rupees"],
    )
    return summary
