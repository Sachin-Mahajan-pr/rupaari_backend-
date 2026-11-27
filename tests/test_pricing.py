"""Unit tests for Server-Side PriceCalculator."""
from datetime import timedelta
import pytest
from django.utils import timezone
from apps.core.models import SiteSettings
from apps.pricing.models import Coupon, CouponType
from apps.pricing.services import PriceCalculator
from tests.factories import VariantFactory


@pytest.mark.django_db
def test_price_calculator_standard_calculation():
    v1 = VariantFactory(price_paise=3000000, mrp_paise=3500000, gst_rate=5.00)
    v2 = VariantFactory(price_paise=1500000, mrp_paise=1800000, gst_rate=5.00)

    items = [
        {"variant": v1, "qty": 1, "gift_wrap": True},
        {"variant": v2, "qty": 1, "gift_wrap": False},
    ]

    breakdown = PriceCalculator.calculate(items=items, is_cod=False)

    # Subtotal: 3000000 + 1500000 = 4500000 (₹45,000)
    assert breakdown.subtotal_paise == 4500000
    assert breakdown.mrp_total_paise == 5300000
    # Shipping free because 4500000 >= free_shipping_threshold_paise (500000)
    assert breakdown.shipping_fee_paise == 0
    # 1 gift wrap = 20000 (₹200)
    assert breakdown.gift_wrap_fee_paise == 20000
    assert breakdown.total_paise == 4520000


@pytest.mark.django_db
def test_price_calculator_gst_split_intra_state_vs_inter_state():
    v = VariantFactory(price_paise=1050000, gst_rate=5.00)
    items = [{"variant": v, "qty": 1, "gift_wrap": False}]

    # Intra-state (Tamil Nadu)
    breakdown_intra = PriceCalculator.calculate(items=items, shipping_state="Tamil Nadu")
    assert breakdown_intra.cgst_paise > 0
    assert breakdown_intra.sgst_paise > 0
    assert breakdown_intra.igst_paise == 0
    assert breakdown_intra.cgst_paise + breakdown_intra.sgst_paise == breakdown_intra.tax_paise

    # Inter-state (Karnataka)
    breakdown_inter = PriceCalculator.calculate(items=items, shipping_state="Karnataka")
    assert breakdown_inter.cgst_paise == 0
    assert breakdown_inter.sgst_paise == 0
    assert breakdown_inter.igst_paise == breakdown_inter.tax_paise


@pytest.mark.django_db
def test_price_calculator_with_capped_percent_coupon():
    v = VariantFactory(price_paise=4000000)  # ₹40,000
    items = [{"variant": v, "qty": 1, "gift_wrap": False}]

    # 10% coupon with cap of ₹2,000 (200000 paise)
    coupon = Coupon.objects.create(
        code="SAVE10",
        type=CouponType.PERCENT,
        value=10,
        max_discount_paise=200000,
        starts_at=timezone.now() - timedelta(days=1),
        ends_at=timezone.now() + timedelta(days=1),
        usage_limit=100,
        is_active=True,
    )

    breakdown = PriceCalculator.calculate(items=items, coupon_code="SAVE10")
    # 10% of 40,000 is 4,000, but cap is 2,000
    assert breakdown.discount_paise == 200000
    assert breakdown.total_paise == 3800000

