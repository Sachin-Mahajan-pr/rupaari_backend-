"""Critical Test Scenario 6:
Coupon expires or hits its limit during checkout.
"""
from datetime import timedelta
import pytest
from django.utils import timezone
from apps.core.exceptions import CouponValidationError
from apps.pricing.models import Coupon, CouponRedemption, CouponType
from apps.pricing.services import PriceCalculator
from tests.factories import UserFactory


@pytest.mark.django_db
def test_coupon_expires_during_checkout():
    # Coupon whose validity period ended
    coupon = Coupon.objects.create(
        code="EXPIRED50",
        type=CouponType.PERCENT,
        value=10,
        starts_at=timezone.now() - timedelta(days=5),
        ends_at=timezone.now() - timedelta(minutes=1),
        usage_limit=100,
        is_active=True,
    )

    with pytest.raises(CouponValidationError, match="This coupon has expired"):
        PriceCalculator.validate_coupon("EXPIRED50", subtotal_paise=1000000)


@pytest.mark.django_db
def test_coupon_hits_global_limit():
    coupon = Coupon.objects.create(
        code="LIMITED10",
        type=CouponType.PERCENT,
        value=10,
        starts_at=timezone.now() - timedelta(days=1),
        ends_at=timezone.now() + timedelta(days=1),
        usage_limit=5,
        usage_count=5,  # Hit limit
        is_active=True,
    )

    with pytest.raises(CouponValidationError, match="maximum global redemptions"):
        PriceCalculator.validate_coupon("LIMITED10", subtotal_paise=1000000)


@pytest.mark.django_db
def test_coupon_hits_per_user_limit():
    user = UserFactory()
    coupon = Coupon.objects.create(
        code="ONCEPERUSER",
        type=CouponType.FLAT,
        value=50000,
        starts_at=timezone.now() - timedelta(days=1),
        ends_at=timezone.now() + timedelta(days=1),
        usage_limit=1000,
        per_user_limit=1,
        is_active=True,
    )

    # First use recorded
    CouponRedemption.objects.create(
        coupon=coupon,
        user=user,
        order_id="00000000-0000-0000-0000-000000000001",
        discount_paise=50000,
    )

    with pytest.raises(CouponValidationError, match="already used this coupon"):
        PriceCalculator.validate_coupon("ONCEPERUSER", subtotal_paise=1000000, user=user)

