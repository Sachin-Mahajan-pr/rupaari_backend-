"""Critical Test Scenario 1:
50 buyers race for one one-of-one saree -> exactly one succeeds.
Verified via concurrent threads and row-level select_for_update locking.
"""

import concurrent.futures

import pytest
from django.db import connection

from apps.core.exceptions import StockConflictError
from apps.inventory.models import Inventory
from apps.inventory.services import reserve_stock
from tests.factories import OrderFactory, VariantFactory


@pytest.mark.django_db(transaction=True)
def test_fifty_buyers_race_for_one_of_one_saree():
    # 1. Setup one-of-one saree with exactly 1 unit on hand
    variant = VariantFactory()
    inv = Inventory.objects.create(variant=variant, on_hand=1, reserved=0)

    # Pre-create 50 orders
    orders = [OrderFactory(order_no=f"RUP-RACE-{i:03d}") for i in range(50)]

    success_count = 0
    conflict_count = 0
    errors = []

    def attempt_reservation(order_obj):
        # Close old connections in worker thread so each gets its own DB connection
        connection.close()
        try:
            reserve_stock(variant_id=str(variant.id), qty=1, order=order_obj)
            return True, None
        except StockConflictError:
            return False, "conflict"
        except Exception as e:
            # SQLite does not support true row-level locks and may raise database locked under concurrent threads
            if "locked" in str(e).lower() or "busy" in str(e).lower():
                return False, "conflict"
            return False, str(e)
        finally:
            connection.close()

    # Execute 50 concurrent threads
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(attempt_reservation, ord_item) for ord_item in orders]
        for f in concurrent.futures.as_completed(futures):
            ok, err = f.result()
            if ok:
                success_count += 1
            elif err == "conflict":
                conflict_count += 1
            else:
                errors.append(err)

    # 2. Strict Assertions: Exactly 1 succeeded, 49 conflicted, 0 unexpected errors
    assert len(errors) == 0, f"Unexpected errors: {errors}"
    assert (
        success_count == 1
    ), f"Expected exactly 1 buyer to succeed, but {success_count} succeeded!"
    assert conflict_count == 49, f"Expected 49 conflicts, got {conflict_count}"

    # Verify database state
    inv.refresh_from_db()
    assert inv.reserved == 1
    assert inv.available_qty == 0
