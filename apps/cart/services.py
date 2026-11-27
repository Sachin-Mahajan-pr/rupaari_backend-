"""Shopping Bag business logic and real-time catalogue/stock revalidation."""

import logging
import secrets
from typing import Any, Dict, Optional

from django.db import transaction

from apps.cart.models import Bag, BagItem, BagStatus
from apps.catalog.models import Variant
from apps.core.exceptions import StockConflictError
from apps.pricing.services import PriceCalculator

logger = logging.getLogger(__name__)


def get_or_create_bag(user=None, guest_token: Optional[str] = None) -> Bag:
    """Finds or initializes an active shopping bag for authenticated user or anonymous guest."""
    if user and user.is_authenticated:
        bag, _ = Bag.objects.get_or_create(user=user, status=BagStatus.ACTIVE)
        return bag

    if guest_token:
        bag = Bag.objects.filter(guest_token=guest_token, status=BagStatus.ACTIVE).first()
        if bag:
            return bag

    token = guest_token or secrets.token_hex(16)
    return Bag.objects.create(guest_token=token, status=BagStatus.ACTIVE)


@transaction.atomic
def add_item_to_bag(
    bag: Bag,
    variant_id: str,
    qty: int = 1,
    gift_wrap: bool = False,
    gift_message: str = "",
) -> BagItem:
    """Adds a saree variant to the bag, creating an initial price snapshot."""
    variant = Variant.objects.select_related("product", "inventory").get(id=variant_id)

    # Initial check on live status and stock availability
    if variant.product.status != "live":
        raise ValueError("This saree is currently not available for purchase.")

    inv = getattr(variant, "inventory", None)
    available = inv.available_qty if inv else 0
    if variant.product.stock_model != "made_to_order" and available < qty:
        raise StockConflictError(
            detail=f"Only {available} piece(s) available for {variant.sku}.",
            data={"variant_id": str(variant.id), "available": available},
        )

    item, created = BagItem.objects.get_or_create(
        bag=bag,
        variant=variant,
        defaults={
            "qty": qty,
            "price_snapshot_paise": variant.price_paise,
            "gift_wrap": gift_wrap,
            "gift_message": gift_message,
        },
    )

    if not created:
        new_qty = item.qty + qty
        if variant.product.stock_model != "made_to_order" and available < new_qty:
            raise StockConflictError(
                detail=f"Cannot add {qty} more. Only {available} piece(s) available.",
                data={"variant_id": str(variant.id), "available": available},
            )
        item.qty = new_qty
        item.gift_wrap = gift_wrap
        item.gift_message = gift_message
        item.save()

    bag.save(update_fields=["updated_at"])
    return item


@transaction.atomic
def update_bag_item(
    item_id: str,
    qty: Optional[int] = None,
    gift_wrap: Optional[bool] = None,
    gift_message: Optional[str] = None,
    bag: Optional[Bag] = None,
) -> BagItem:
    """Updates quantity or gift wrap preferences of a bag item (enforcing bag ownership)."""
    qs = BagItem.objects.select_related("variant__inventory", "variant__product")
    if bag is not None:
        item = qs.get(id=item_id, bag=bag)
    else:
        item = qs.get(id=item_id)
    if qty is not None:
        if qty <= 0:
            item.delete()
            return item

        inv = getattr(item.variant, "inventory", None)
        available = inv.available_qty if inv else 0
        if item.variant.product.stock_model != "made_to_order" and available < qty:
            raise StockConflictError(
                detail=f"Only {available} piece(s) available for {item.variant.sku}.",
                data={"variant_id": str(item.variant.id), "available": available},
            )
        item.qty = qty

    if gift_wrap is not None:
        item.gift_wrap = gift_wrap
    if gift_message is not None:
        item.gift_message = gift_message

    item.save()
    item.bag.save(update_fields=["updated_at"])
    return item


def remove_bag_item(item_id: str, bag: Optional[Bag] = None) -> bool:
    """Removes an item from the shopping bag (enforcing bag ownership)."""
    qs = BagItem.objects.filter(id=item_id)
    if bag is not None:
        qs = qs.filter(bag=bag)
    deleted_count, _ = qs.delete()
    return deleted_count > 0


def apply_coupon(bag: Bag, coupon_code: str):
    """Applies a promotional coupon to the shopping bag."""
    revalidation = revalidate_bag(bag)
    subtotal = revalidation["pricing"]["subtotal_paise"]
    coupon = PriceCalculator.validate_coupon(coupon_code, subtotal, bag.user)
    bag.coupon = coupon
    bag.save(update_fields=["coupon", "updated_at"])
    return coupon


def remove_coupon(bag: Bag):
    """Removes any coupon applied to the bag."""
    bag.coupon = None
    bag.save(update_fields=["coupon", "updated_at"])


def revalidate_bag(bag: Bag) -> Dict[str, Any]:
    """Revalidates stock, price and live status on EVERY read; flags changes to client.

    Adheres strictly to Cart Business Rules.
    """
    items_data = []
    warnings = []
    has_conflicts = False
    calculator_items = []

    bag_items = (
        bag.items.select_related("variant__product", "variant__inventory")
        .prefetch_related("variant__product__media")
        .all()
    )

    for item in bag_items:
        variant = item.variant
        product = variant.product
        inv = getattr(variant, "inventory", None)
        available = inv.available_qty if inv else 0

        item_warning = None
        is_available = True

        # 1. Check live status
        if product.status != "live":
            is_available = False
            has_conflicts = True
            item_warning = f"'{product.title}' is no longer available on the storefront."
            warnings.append(item_warning)

        # 2. Check stock
        elif product.stock_model != "made_to_order" and available < item.qty:
            has_conflicts = True
            if available == 0:
                is_available = False
                item_warning = f"'{product.title}' is currently out of stock."
            else:
                item_warning = f"Only {available} piece(s) available for '{product.title}'."
            warnings.append(item_warning)

        # 3. Check price change
        if variant.price_paise != item.price_snapshot_paise:
            has_conflicts = True
            old_rs = item.price_snapshot_paise / 100.0
            new_rs = variant.price_paise / 100.0
            price_warning = (
                f"Price for '{product.title}' updated from ₹{old_rs:,.0f} to ₹{new_rs:,.0f}."
            )
            warnings.append(price_warning)
            # Update snapshot
            item.price_snapshot_paise = variant.price_paise
            item.save(update_fields=["price_snapshot_paise"])

        primary_media = product.media.filter(is_primary=True).first() or product.media.first()
        media_url = primary_media.file.url if primary_media and primary_media.file else None

        items_data.append(
            {
                "id": str(item.id),
                "variant_id": str(variant.id),
                "product_title": product.title,
                "product_slug": product.slug,
                "sku": variant.sku,
                "color_name": variant.color_name,
                "color_hex": variant.color_hex,
                "qty": item.qty,
                "price_paise": variant.price_paise,
                "price_in_rupees": variant.price_in_rupees,
                "mrp_paise": variant.mrp_paise,
                "mrp_in_rupees": variant.mrp_in_rupees,
                "gift_wrap": item.gift_wrap,
                "gift_message": item.gift_message,
                "image": media_url,
                "is_available": is_available,
                "warning": item_warning,
            }
        )

        if is_available:
            calculator_items.append(
                {
                    "variant": variant,
                    "qty": item.qty,
                    "gift_wrap": item.gift_wrap,
                }
            )

    # Recalculate totals via PriceCalculator
    coupon_code = bag.coupon.code if bag.coupon else None
    pricing = PriceCalculator.calculate(
        items=calculator_items,
        coupon_code=coupon_code,
        user=bag.user,
    )

    return {
        "bag_id": str(bag.id),
        "guest_token": bag.guest_token,
        "items": items_data,
        "pricing": pricing.to_dict(),
        "warnings": warnings,
        "has_conflicts": has_conflicts,
        "item_count": sum(i["qty"] for i in items_data if i["is_available"]),
    }


@transaction.atomic
def merge_guest_bag(user, guest_token: str):
    """Merges items from an anonymous guest bag into the customer's authenticated bag."""
    guest_bag = Bag.objects.filter(guest_token=guest_token, status=BagStatus.ACTIVE).first()
    if not guest_bag:
        return

    user_bag, _ = Bag.objects.get_or_create(user=user, status=BagStatus.ACTIVE)
    if guest_bag.id == user_bag.id:
        return

    for g_item in guest_bag.items.all():
        u_item = BagItem.objects.filter(bag=user_bag, variant=g_item.variant).first()
        if u_item:
            u_item.qty += g_item.qty
            u_item.gift_wrap = u_item.gift_wrap or g_item.gift_wrap
            if g_item.gift_message and not u_item.gift_message:
                u_item.gift_message = g_item.gift_message
            u_item.save()
        else:
            g_item.bag = user_bag
            g_item.save(update_fields=["bag"])

    if guest_bag.coupon and not user_bag.coupon:
        user_bag.coupon = guest_bag.coupon
        user_bag.save(update_fields=["coupon"])

    guest_bag.status = BagStatus.MERGED
    guest_bag.save(update_fields=["status"])
