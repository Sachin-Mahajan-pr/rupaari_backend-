"""Celery configuration for RUPAARI."""

import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("rupaari")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

# Celery Beat Periodic Tasks Configuration (Backend Plan §7.9)
app.conf.beat_schedule = {
    #
    "s Every 30 minutes for shipments without recent updatesync-tracking-every-30-mins": {
        "task": "apps.shipping.tasks.sync_tracking",
        "schedule": crontab(minute="*/30"),
    },
    # Hourly abandoned bag reminders (consented customers)
    "abandoned-bag-reminders-hourly": {
        "task": "apps.notifications.tasks.abandoned_bag_reminders",
        "schedule": crontab(minute=0),
    },
    # Nightly: expire old guest bags and stale OTP records
    "expire-old-bags-and-otps-nightly": {
        "task": "apps.cart.tasks.expire_old_bags_and_otps",
        "schedule": crontab(hour=2, minute=0),
    },
    # Nightly: reconcile gateway payment records against orders
    "reconcile-payments-nightly": {
        "task": "apps.payments.tasks.reconcile_payments",
        "schedule": crontab(hour=3, minute=0),
    },
    # Nightly: close delivered orders after the return window ends
    "close-orders-after-return-window-nightly": {
        "task": "apps.orders.tasks.close_orders_after_return_window",
        "schedule": crontab(hour=4, minute=0),
    },
    # Daily: refresh courier pincode serviceability
    "refresh-pincode-serviceability-daily": {
        "task": "apps.shipping.tasks.refresh_pincode_serviceability",
        "schedule": crontab(hour=5, minute=0),
    },
    # Every morning: daily sales report and low stock report
    "daily-sales-and-low-stock-reports-morning": {
        "task": "apps.reports.tasks.send_morning_reports",
        "schedule": crontab(hour=8, minute=0),
    },
    # Weekly: COD remittance and returns reconciliation (Every Monday at 9:00 AM)
    "weekly-cod-and-returns-reconciliation": {
        "task": "apps.reports.tasks.weekly_cod_and_returns_reconciliation",
        "schedule": crontab(day_of_week=1, hour=9, minute=0),
    },
    # Monthly: GST summary report (1st of every month at 6:00 AM)
    "monthly-gst-summary": {
        "task": "apps.reports.tasks.monthly_gst_summary",
        "schedule": crontab(day_of_month=1, hour=6, minute=0),
    },
}
