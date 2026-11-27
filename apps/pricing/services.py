"""Centralized Server-Side Pricing Calculator for RUPAARI.
Implements Non-Negotiable Rule 2 (Paise integers) and Rule 4 (Server-side calculation).
"""

import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List, Optional

from django.utils import timezone

from apps.core.exceptions import CouponValidationError
from apps.core.models import SiteSettings
from apps.pricing.models import Coupon, CouponRedemption, CouponType

logger = logging.getLogger(__name__)

WAREHOUSE_STATE = "TAMIL NADU"  # Origin warehouse state for GST determination


@dataclass
class PricingBreakdown:
    subtotal_paise: int
    mrp_total_paise: int
    discount_paise: int
    gift_wrap_fee_paise: int
    shipping_fee_paise: int
    cod_fee_paise: int
    tax_paise: int
    cgst_paise: int
    sgst_paise: int
    igst_paise: int
    total_paise: int
    coupon_applied: Optional[str]
    currency: str = "INR"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "currency": self.currency,
            "subtotal_paise": self.subtotal_paise,
            "mrp_total_paise": self.mrp_total_paise,
            "discount_paise": self.discount_paise,
            "gift_wrap_fee_paise": self.gift_wrap_fee_paise,
            "shipping_fee_paise": self.shipping_fee_paise,
            "cod_fee_paise": self.cod_fee_paise,
            "tax_paise": self.tax_paise,
            "cgst_paise": self.cgst_paise,
            "sgst_paise": self.sgst_paise,
            "igst_paise": self.igst_paise,
            "total_paise": self.total_paise,
            "total_in_rupees": self.total_paise / 100.0,
            "coupon_applied": self.coupon_applied,
        }


class PriceCalculator:
    """The single authoritative pricing calculation engine."""

    @classmethod
    def validate_coupon(cls, coupon_code: str, subtotal_paise: int, user=None) -> Coupon:
        """Validates coupon validity, date window, cart min, and user usage limits."""
        if not coupon_code:
            raise CouponValidationError("No coupon code provided.")

        coupon = Coupon.objects.filter(code__iexact=coupon_code.strip()).first()
        if not coupon:
            raise CouponValidationError("Invalid coupon code.")

        if not coupon.is_active:
            raise CouponValidationError("This coupon is no longer active.")

        now = timezone.now()
        if now < coupon.starts_at:
            raise CouponValidationError("This coupon promotion has not started yet.")
        if now > coupon.ends_at:
            raise CouponValidationError("This coupon has expired.")

        if coupon.usage_count >= coupon.usage_limit:
            raise CouponValidationError("This coupon has reached its maximum global redemptions.")

        if subtotal_paise < coupon.min_cart_paise:
            min_rs = coupon.min_cart_paise // 100
            raise CouponValidationError(f"Cart minimum of ₹{min_rs:,} is required for this coupon.")

        if user and user.is_authenticated:
            user_uses = CouponRedemption.objects.filter(coupon=coupon, user=user).count()
            if user_uses >= coupon.per_user_limit:
                raise CouponValidationError(
                    "You have already used this coupon the maximum allowed times."
                )

        return coupon

    @classmethod
    def calculate(
        cls,
        *,
        items: List[Dict[str, Any]],
        coupon_code: Optional[str] = None,
        user=None,
        is_cod: bool = False,
        shipping_state: Optional[str] = None,
    ) -> PricingBreakdown:
        """Computes all pricing strictly in integer paise with zero floats."""
        site_settings = SiteSettings.get_settings()

        subtotal_paise = 0
        mrp_total_paise = 0
        gift_wrap_count = 0
        total_tax_paise = 0

        for item in items:
            variant = item["variant"]
            qty = item["qty"]
            price = variant.price_paise
            mrp = variant.mrp_paise or price

            item_subtotal = price * qty
            subtotal_paise += item_subtotal
            mrp_total_paise += mrp * qty

            if item.get("gift_wrap"):
                gift_wrap_count += qty

            # Tax calculation (GST slab)
            # GST is included in retail price: Base = Price / (1 + Rate)
            # Tax = Price - Base
            rate = Decimal(str(variant.gst_rate or 5.00))
            # Integer calculation: (item_subtotal * rate) / (100 + rate)
            # To preserve precision without floats:
            tax_rate_int = int(rate * 100)  # e.g., 5.00% -> 500
            item_tax = (item_subtotal * tax_rate_int) // (10000 + tax_rate_int)
            total_tax_paise += item_tax

        # 2. Gift wrap fee
        gift_wrap_fee_paise = gift_wrap_count * site_settings.gift_wrap_fee_paise

        # 3. Discount calculation
        discount_paise = 0
        applied_coupon_obj: Optional[Coupon] = None
        free_shipping_via_coupon = False

        if coupon_code:
            try:
                coupon = cls.validate_coupon(coupon_code, subtotal_paise, user)
                applied_coupon_obj = coupon

                if coupon.type == CouponType.PERCENT:
                    calculated_discount = (subtotal_paise * coupon.value) // 100
                    if coupon.max_discount_paise:
                        discount_paise = min(calculated_discount, coupon.max_discount_paise)
                    else:
                        discount_paise = calculated_discount
                elif coupon.type == CouponType.FLAT:
                    discount_paise = min(subtotal_paise, coupon.value)
                elif coupon.type == CouponType.FREE_SHIPPING:
                    free_shipping_via_coupon = True
            except CouponValidationError as e:
                logger.info("Coupon validation failed: %s", e)
                # If invalid during pricing revalidation, discount remains 0

        # 4. Shipping fee
        if (
            free_shipping_via_coupon
            or subtotal_paise >= site_settings.free_shipping_threshold_paise
        ):
            shipping_fee_paise = 0
        else:
            shipping_fee_paise = site_settings.default_shipping_fee_paise

        # 5. COD fee
        cod_fee_paise = site_settings.cod_fee_paise if (is_cod and site_settings.cod_enabled) else 0

        # 6. Total
        total_paise = max(
            0,
            subtotal_paise
            - discount_paise
            + gift_wrap_fee_paise
            + shipping_fee_paise
            + cod_fee_paise,
        )

        # 7. Indian GST Tax Split (CGST + SGST vs IGST)
        dest_state = (shipping_state or "").strip().upper()
        if dest_state and dest_state == WAREHOUSE_STATE:
            # Intra-state: Split 50-50 into CGST and SGST
            cgst_paise = total_tax_paise // 2
            sgst_paise = total_tax_paise - cgst_paise
            igst_paise = 0
        else:
            # Inter-state or unspecified: Full IGST
            cgst_paise = 0
            sgst_paise = 0
            igst_paise = total_tax_paise

        return PricingBreakdown(
            subtotal_paise=subtotal_paise,
            mrp_total_paise=mrp_total_paise,
            discount_paise=discount_paise,
            gift_wrap_fee_paise=gift_wrap_fee_paise,
            shipping_fee_paise=shipping_fee_paise,
            cod_fee_paise=cod_fee_paise,
            tax_paise=total_tax_paise,
            cgst_paise=cgst_paise,
            sgst_paise=sgst_paise,
            igst_paise=igst_paise,
            total_paise=total_paise,
            coupon_applied=applied_coupon_obj.code if applied_coupon_obj else None,
        )
