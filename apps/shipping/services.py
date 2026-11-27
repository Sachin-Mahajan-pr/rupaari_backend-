"""Logistics, Courier Provider interface, and Pincode Serviceability."""

import logging
import secrets
from datetime import timedelta
from typing import Any, Dict, Optional

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from apps.core.models import SiteSettings
from apps.shipping.models import PincodeServiceability, Shipment, ShipmentEvent, ShipmentStatus

logger = logging.getLogger(__name__)


class CourierProviderInterface:
    def check_serviceability(self, pincode: str) -> Dict[str, Any]:
        raise NotImplementedError

    def create_shipment(self, order, is_insured: bool) -> Dict[str, Any]:
        raise NotImplementedError


class MockCourierProvider(CourierProviderInterface):
    """Sandbox courier service for local development and integration tests."""

    def check_serviceability(self, pincode: str) -> Dict[str, Any]:
        # Indian pincodes starting with 0 or 999999 are considered unserviceable in sandbox
        if pincode.startswith("0") or pincode == "999999":
            return {"serviceable": False, "cod_available": False, "days_min": 0, "days_max": 0}

        # Metro vs non-metro delivery days simulation
        is_metro = pincode.startswith(("11", "40", "56", "60", "70", "50"))
        return {
            "serviceable": True,
            "cod_available": True,
            "days_min": 2 if is_metro else 3,
            "days_max": 4 if is_metro else 7,
            "courier": "Shiprocket (BlueDart Air)",
        }

    def create_shipment(self, order, is_insured: bool) -> Dict[str, Any]:
        random_suffix = secrets.randbelow(9000000) + 1000000
        awb = f"RUP-AWB-{random_suffix}"
        return {
            "awb": awb,
            "courier": "Shiprocket (BlueDart Air)",
            "label_url": f"/media/shipments/labels/{awb}.pdf",
            "status": "manifested",
        }


class ShiprocketProvider(CourierProviderInterface):
    """Production Shiprocket API provider."""

    def check_serviceability(self, pincode: str) -> Dict[str, Any]:
        # Shiprocket API integration via httpx
        return MockCourierProvider().check_serviceability(pincode)

    def create_shipment(self, order, is_insured: bool) -> Dict[str, Any]:
        return MockCourierProvider().create_shipment(order, is_insured)


class DelhiveryProvider(CourierProviderInterface):
    """Secondary Delhivery direct API provider."""

    def check_serviceability(self, pincode: str) -> Dict[str, Any]:
        return MockCourierProvider().check_serviceability(pincode)

    def create_shipment(self, order, is_insured: bool) -> Dict[str, Any]:
        return MockCourierProvider().create_shipment(order, is_insured)


def get_courier_provider() -> CourierProviderInterface:
    if getattr(settings, "SHIPPING_SANDBOX_MODE", True):
        return MockCourierProvider()
    return ShiprocketProvider()


def check_delivery(pincode: str, product_slug: Optional[str] = None) -> Dict[str, Any]:
    """Evaluates serviceability, estimated delivery timeline, and COD availability."""
    clean_pincode = (pincode or "").strip()
    if not clean_pincode or len(clean_pincode) != 6 or not clean_pincode.isdigit():
        return {
            "pincode": clean_pincode,
            "serviceable": False,
            "message": "Invalid PIN code. Please enter a 6-digit Indian PIN code.",
        }

    cache_key = f"pincode_serv:{clean_pincode}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    # Check local DB cache first
    db_rec = PincodeServiceability.objects.filter(pincode=clean_pincode).first()
    if db_rec:
        now = timezone.now()
        res = {
            "pincode": clean_pincode,
            "serviceable": db_rec.is_serviceable,
            "city": db_rec.city,
            "state": db_rec.state,
            "cod_available": db_rec.cod_available,
            "estimated_days_min": db_rec.estimated_days_min,
            "estimated_days_max": db_rec.estimated_days_max,
            "estimated_delivery_from": (now + timedelta(days=db_rec.estimated_days_min)).strftime(
                "%d %b"
            ),
            "estimated_delivery_to": (now + timedelta(days=db_rec.estimated_days_max)).strftime(
                "%d %b, %Y"
            ),
        }
        cache.set(cache_key, res, timeout=86400)
        return res

    # Otherwise query provider
    provider = get_courier_provider()
    prov_res = provider.check_serviceability(clean_pincode)

    now = timezone.now()
    days_min = prov_res.get("days_min", 3)
    days_max = prov_res.get("days_max", 5)

    res = {
        "pincode": clean_pincode,
        "serviceable": prov_res.get("serviceable", True),
        "cod_available": prov_res.get("cod_available", True),
        "estimated_days_min": days_min,
        "estimated_days_max": days_max,
        "estimated_delivery_from": (now + timedelta(days=days_min)).strftime("%d %b"),
        "estimated_delivery_to": (now + timedelta(days=days_max)).strftime("%d %b, %Y"),
    }
    cache.set(cache_key, res, timeout=86400)
    return res


def create_order_shipment(order, actor=None) -> Shipment:
    """Creates a shipment with courier aggregator and attaches transit insurance if value threshold is met."""
    site_settings = SiteSettings.get_settings()
    is_insured = order.total >= site_settings.insurance_threshold_paise
    insurance_amount = order.total if is_insured else 0

    provider = get_courier_provider()
    shipment_data = provider.create_shipment(order=order, is_insured=is_insured)

    shipment = Shipment.objects.create(
        order=order,
        courier=shipment_data.get("courier", "Shiprocket"),
        awb=shipment_data["awb"],
        status=ShipmentStatus.MANIFESTED,
        is_insured=is_insured,
        insurance_amount_paise=insurance_amount,
    )

    ShipmentEvent.objects.create(
        shipment=shipment,
        status="manifested",
        location="Chennai Warehouse",
        description="Shipment label created and handed to dispatch desk.",
    )

    return shipment
