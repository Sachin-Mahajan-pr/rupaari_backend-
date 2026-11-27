"""Critical Test Scenario 7:
Admin changes the price after the bag was created.
Revalidated on bag read & checkout start returning conflict.
"""

import pytest

from apps.cart.models import Bag, BagItem
from apps.cart.services import add_item_to_bag, revalidate_bag
from apps.core.exceptions import StockConflictError
from apps.inventory.models import Inventory
from apps.orders.services import start_checkout
from tests.factories import VariantFactory


@pytest.mark.django_db
def test_admin_changes_price_after_bag_creation():
    variant = VariantFactory(price_paise=3500000)
    Inventory.objects.create(variant=variant, on_hand=1, reserved=0)
    bag = Bag.objects.create(guest_token="guest_test_price_change")

    # 1. Customer adds saree at ₹35,000
    item = add_item_to_bag(bag=bag, variant_id=str(variant.id), qty=1)
    assert item.price_snapshot_paise == 3500000

    # 2. Admin changes price to ₹38,000
    variant.price_paise = 3800000
    variant.save()

    # 3. Customer views bag -> revalidation detects price mismatch
    reval = revalidate_bag(bag)
    assert reval["has_conflicts"] is True
    assert any(
        "Price for" in w and "updated from ₹35,000 to ₹38,000" in w for w in reval["warnings"]
    )
    assert reval["pricing"]["subtotal_paise"] == 3800000

    # 4. If bag was conflicting, start_checkout raises StockConflictError (409)
    # Simulate a bag that has conflict before revalidation
    bag2 = Bag.objects.create(guest_token="guest_conflict")
    BagItem.objects.create(bag=bag2, variant=variant, qty=1, price_snapshot_paise=3000000)

    with pytest.raises(StockConflictError):
        start_checkout(
            bag=bag2,
            shipping_address={
                "name": "Test",
                "phone": "+919876543210",
                "city": "Chennai",
                "pincode": "600001",
            },
        )
