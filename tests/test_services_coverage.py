import json
import pytest
from apps.catalog.models import Product, ProductStatus, Variant
from apps.inventory.models import Inventory, MovementType, StockMovement
from apps.inventory.services import (
    adjust_inventory,
    mark_as_sold_offline,
    restock_return,
    reserve_stock,
    release_reservation,
)
from apps.core.exceptions import StockConflictError
from apps.orders.models import Order, OrderItem, OrderStatus, PaymentStatus, FulfilmentStatus
from apps.orders.services import (
    create_manual_admin_order,
    generate_invoice_for_order as generate_gst_invoice,
    transition_order_status,
)
from apps.payments.models import Payment, PaymentRecordStatus, PaymentProvider, RefundStatus
from apps.payments.services import (
    initialize_checkout_payment,
    initiate_order_refund,
    process_razorpay_webhook_payload,
)
from apps.payments.tasks import reconcile_payments
from apps.returns.models import ReturnRequest, ReturnStatus
from tests.factories import VariantFactory, OrderFactory, UserFactory


@pytest.mark.django_db(transaction=True)
def test_inventory_services_full():
    variant = VariantFactory()
    inv = Inventory.objects.create(variant=variant, on_hand=10, reserved=2)
    user = UserFactory(is_staff=True)

    # 1. Adjust inventory
    inv = adjust_inventory(variant_id=str(variant.id), new_on_hand=15, reason="Audit restock", actor=user)
    assert inv.on_hand == 15
    assert StockMovement.objects.filter(variant=variant, type=MovementType.ADJUST).exists()

    # 2. Adjust inventory below reserved fails
    with pytest.raises(ValueError, match="Cannot set on_hand"):
        adjust_inventory(variant_id=str(variant.id), new_on_hand=1, reason="Faulty adjustment", actor=user)

    # 3. Adjust inventory without reason fails
    with pytest.raises(ValueError, match="A reason is required"):
        adjust_inventory(variant_id=str(variant.id), new_on_hand=12, reason="", actor=user)

    # 4. Mark as sold offline
    mark_as_sold_offline(variant_id=str(variant.id), qty=3, actor=user, note="Sold at boutique")
    inv.refresh_from_db()
    assert inv.on_hand == 12
    assert StockMovement.objects.filter(variant=variant, type=MovementType.OFFLINE_SALE).exists()

    # 5. Mark as sold offline conflict if insufficient available
    with pytest.raises(StockConflictError):
        mark_as_sold_offline(variant_id=str(variant.id), qty=20, actor=user, note="Over-sell attempt")

    # 6. Restock return
    order = OrderFactory(total=2000000)
    order_item = OrderItem.objects.create(
        order=order,
        variant=variant,
        title_snapshot="Silk Saree",
        sku=variant.sku,
        qty=2,
        unit_price=1000000,
    )
    ret_req = ReturnRequest.objects.create(
        order=order,
        item=order_item,
        status=ReturnStatus.INSPECTED,
        reason_code="color_variation",
    )
    restock_return(variant_id=str(variant.id), qty=2, return_request=ret_req, actor=user)
    inv.refresh_from_db()
    assert inv.on_hand == 14
    assert StockMovement.objects.filter(variant=variant, type=MovementType.RETURN).exists()


@pytest.mark.django_db(transaction=True)
def test_payments_services_full():
    order = OrderFactory(total=3000000, status=OrderStatus.DRAFT)
    
    # 1. Initialize checkout payment
    pay_init = initialize_checkout_payment(order=order)
    assert "provider_order_id" in pay_init
    assert pay_init["amount"] == 3000000
    order.refresh_from_db()
    assert order.status == OrderStatus.PENDING_PAYMENT

    # 2. Process Razorpay webhook - order.paid
    payload_paid = {
        "event": "order.paid",
        "payload": {
            "order": {
                "entity": {
                    "id": pay_init["provider_order_id"],
                    "amount": 3000000,
                    "currency": "INR",
                }
            },
            "payment": {
                "entity": {
                    "id": "pay_test_wh_12345",
                    "order_id": pay_init["provider_order_id"],
                    "amount": 3000000,
                    "currency": "INR",
                    "method": "upi",
                }
            }
        }
    }
    wh_bytes = json.dumps(payload_paid).encode("utf-8")
    wh_res = process_razorpay_webhook_payload(payload_bytes=wh_bytes, signature="mock_valid_webhook_signature")
    assert wh_res["status"] == "confirmed"
    order.refresh_from_db()
    assert order.status == OrderStatus.CONFIRMED

    # 3. Initiate refund
    refund = initiate_order_refund(order=order, amount=1000000, reason="Customer goodwill partial refund")
    assert refund.status == RefundStatus.PROCESSED
    assert refund.amount == 1000000

    # 4. Webhook unknown event ignored gracefully
    payload_unknown = {"event": "dispute.created", "payload": {}}
    wh_unknown = process_razorpay_webhook_payload(
        payload_bytes=json.dumps(payload_unknown).encode("utf-8"),
        signature="mock_valid_webhook_signature",
    )
    assert wh_unknown["status"] == "received"

    # 5. Reconcile daily payments
    rec = reconcile_payments()
    assert rec is True


@pytest.mark.django_db(transaction=True)
def test_orders_manual_creation_and_gst_invoice():
    staff_user = UserFactory(is_staff=True, phone="+919840998877")
    variant = VariantFactory(price_paise=2500000)
    Inventory.objects.create(variant=variant, on_hand=3, reserved=0)

    # 1. Manual order creation for WhatsApp sale
    manual_order = create_manual_admin_order(
        customer_phone="+919876543210",
        customer_name="Lakshmi Priya",
        items_data=[{"variant_id": str(variant.id), "qty": 1}],
        shipping_address={
            "name": "Lakshmi Priya",
            "phone": "+919876543210",
            "line1": "Poes Garden",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "pincode": "600086",
        },
        staff_actor=staff_user,
        payment_method="bank_transfer",
        notes="Phone consultation order",
    )
    assert manual_order.order_no.startswith("RUP-")
    assert manual_order.status == OrderStatus.CONFIRMED

    # 2. Generate GST invoice
    invoice = generate_gst_invoice(order=manual_order)
    assert invoice.invoice_number.startswith("RUP/")
    assert invoice.order.tax > 0
