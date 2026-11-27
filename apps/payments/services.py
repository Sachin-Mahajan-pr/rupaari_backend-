"""Authoritative Payments, Gateway Provider, Signature Verification, and Webhook processing.
Implements Non-Negotiable Rule 5 (Never trust browser, signature/webhook verification, idempotency).
"""

import hashlib
import hmac
import json
import logging
import secrets
from typing import Any, Dict, Optional

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.inventory.services import reserve_stock
from apps.orders.models import Order, OrderStatus, PaymentStatus
from apps.orders.services import transition_order_status
from apps.payments.models import Payment, PaymentProvider, PaymentRecordStatus, Refund, RefundStatus

logger = logging.getLogger(__name__)


class PaymentGatewayInterface:
    def create_order(self, order: Order) -> Dict[str, Any]:
        raise NotImplementedError

    def verify_signature(self, order_id: str, payment_id: str, signature: str) -> bool:
        raise NotImplementedError

    def refund(self, payment_id: str, amount_paise: int, notes: str) -> Dict[str, Any]:
        raise NotImplementedError


class MockRazorpayGateway(PaymentGatewayInterface):
    """Sandbox gateway simulating Razorpay without requiring production credentials."""

    def create_order(self, order: Order) -> Dict[str, Any]:
        simulated_id = f"order_mock_{order.order_no.replace('-', '_')}_{secrets.randbelow(1000)}"
        return {
            "id": simulated_id,
            "amount": order.total,
            "currency": "INR",
            "receipt": order.order_no,
            "status": "created",
        }

    def verify_signature(self, order_id: str, payment_id: str, signature: str) -> bool:
        # In test sandbox, accept test signatures or mock secret hashes
        if signature.startswith("valid_mock_sig"):
            return True
        expected = hmac.new(
            getattr(settings, "RAZORPAY_KEY_SECRET", "dummy_secret").encode(),
            f"{order_id}|{payment_id}".encode(),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    def refund(self, payment_id: str, amount_paise: int, notes: str) -> Dict[str, Any]:
        return {
            "id": f"rfnd_mock_{secrets.randbelow(1000000)}",
            "amount": amount_paise,
            "status": "processed",
        }


class RazorpayGateway(PaymentGatewayInterface):
    """Production Razorpay Gateway using official SDK."""

    def __init__(self):
        try:
            import razorpay

            self.client = razorpay.Client(
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
            )
        except Exception:
            self.client = None

    def create_order(self, order: Order) -> Dict[str, Any]:
        if not self.client:
            return MockRazorpayGateway().create_order(order)
        data = {
            "amount": order.total,
            "currency": "INR",
            "receipt": order.order_no,
            "payment_capture": 1,
        }
        return self.client.order.create(data=data)

    def verify_signature(self, order_id: str, payment_id: str, signature: str) -> bool:
        if not self.client:
            return MockRazorpayGateway().verify_signature(order_id, payment_id, signature)
        try:
            self.client.utility.verify_payment_signature(
                {
                    "razorpay_order_id": order_id,
                    "razorpay_payment_id": payment_id,
                    "razorpay_signature": signature,
                }
            )
            return True
        except Exception as e:
            logger.warning("Razorpay signature verification rejected: %s", e)
            return False

    def refund(self, payment_id: str, amount_paise: int, notes: str) -> Dict[str, Any]:
        if not self.client:
            return MockRazorpayGateway().refund(payment_id, amount_paise, notes)
        return self.client.payment.refund(
            payment_id, {"amount": amount_paise, "notes": {"reason": notes}}
        )


def get_payment_gateway() -> PaymentGatewayInterface:
    if getattr(settings, "PAYMENTS_SANDBOX_MODE", True):
        return MockRazorpayGateway()
    return RazorpayGateway()


@transaction.atomic
def initialize_checkout_payment(order: Order) -> Dict[str, Any]:
    """Step 4 of Checkout: creates Razorpay order and transitions status to Pending Payment."""
    gateway = get_payment_gateway()
    rzp_order = gateway.create_order(order=order)
    provider_order_id = rzp_order["id"]

    payment, _ = Payment.objects.get_or_create(
        order=order,
        provider_order_id=provider_order_id,
        defaults={
            "provider": PaymentProvider.RAZORPAY,
            "amount": order.total,
            "currency": "INR",
            "status": PaymentRecordStatus.CREATED,
        },
    )

    if order.status == OrderStatus.DRAFT:
        transition_order_status(
            order=order,
            to_status=OrderStatus.PENDING_PAYMENT,
            actor_type="system",
            actor="checkout_pay",
            payload={"provider_order_id": provider_order_id},
        )

    return {
        "order_id": str(order.id),
        "order_no": order.order_no,
        "provider_order_id": provider_order_id,
        "amount": order.total,
        "currency": "INR",
        "key_id": getattr(settings, "RAZORPAY_KEY_ID", "rzp_test_placeholder_key_id"),
    }


@transaction.atomic
def verify_and_capture_payment(
    *,
    order: Order,
    provider_order_id: str,
    provider_payment_id: str,
    signature: str = "",
    method: str = "upi",
    webhook_verified: bool = False,
) -> Dict[str, Any]:
    """Step 5 of Checkout: Verifies signature & amount.
    Whichever arrives first (browser callback or webhook) wins; duplicate is an idempotent no-op.
    """
    # Lock order row to prevent simultaneous browser callback + webhook race conditions
    order = Order.objects.select_for_update().get(pk=order.pk)

    # 1. Idempotency on provider_payment_id
    existing_captured = Payment.objects.filter(
        provider_payment_id=provider_payment_id,
        status=PaymentRecordStatus.CAPTURED,
    ).first()
    if existing_captured:
        logger.info("Payment %s already captured. Idempotent return.", provider_payment_id)
        return {"status": "already_confirmed", "order_no": order.order_no}

    # 2. Cryptographic signature check (skipped only when already HMAC-verified via Razorpay webhook)
    gateway = get_payment_gateway()
    if not webhook_verified:
        is_valid = gateway.verify_signature(
            order_id=provider_order_id,
            payment_id=provider_payment_id,
            signature=signature,
        )
        if not is_valid:
            Payment.objects.filter(order=order, provider_order_id=provider_order_id).update(
                status=PaymentRecordStatus.FAILED,
                failure_code="invalid_signature",
                failure_reason="Cryptographic signature verification failed.",
            )
            raise ValueError("Cryptographic payment signature verification failed.")

    # 3. Handle Late Payment arriving after reservation expired
    if order.status == OrderStatus.EXPIRED:
        logger.info(
            "Late payment for expired order %s. Checking if pieces still available...",
            order.order_no,
        )
        can_reclaim = True
        for item in order.items.all():
            inv = getattr(item.variant, "inventory", None)
            if not inv or (inv.on_hand - inv.reserved) < item.qty:
                can_reclaim = False
                break

        if can_reclaim:
            for item in order.items.all():
                reserve_stock(variant_id=str(item.variant_id), qty=item.qty, order=order)
            # Reopen order to pending payment
            order.status = OrderStatus.PENDING_PAYMENT
            order.save(update_fields=["status"])
        else:
            # Saree was bought by someone else in the meantime -> Auto-refund!
            logger.warning(
                "Saree no longer free for expired order %s. Triggering automatic refund.",
                order.order_no,
            )
            gateway.refund(
                provider_payment_id, order.total, "Late payment after piece sold to another buyer"
            )
            Payment.objects.create(
                order=order,
                provider_order_id=provider_order_id,
                provider_payment_id=provider_payment_id,
                amount=order.total,
                status=PaymentRecordStatus.REFUNDED,
                signature_verified=True,
            )
            return {
                "status": "auto_refunded",
                "message": "Piece was sold to another customer while checkout expired. Refund initiated.",
            }

    # 4. Record Payment as Captured
    payment, _ = Payment.objects.update_or_create(
        order=order,
        provider_order_id=provider_order_id,
        defaults={
            "amount": order.total,
            "provider_payment_id": provider_payment_id,
            "status": PaymentRecordStatus.CAPTURED,
            "signature_verified": True,
            "method": method,
            "captured_at": timezone.now(),
        },
    )

    order.payment_status = PaymentStatus.CAPTURED
    order.save(update_fields=["payment_status"])

    # 5. In ONE transaction, convert reserved stock to sold and set order Confirmed
    if order.status in (OrderStatus.PENDING_PAYMENT, OrderStatus.DRAFT):
        transition_order_status(
            order=order,
            to_status=OrderStatus.CONFIRMED,
            actor_type="payment_gateway",
            actor=provider_payment_id,
            payload={"provider_payment_id": provider_payment_id, "method": method},
        )

    return {"status": "confirmed", "order_no": order.order_no, "payment_id": str(payment.id)}


@transaction.atomic
def process_razorpay_webhook_payload(payload_bytes: bytes, signature: str) -> Dict[str, Any]:
    """Verifies and processes incoming Razorpay webhooks.

    Safe against duplicates and out-of-order events.
    """
    secret = getattr(settings, "RAZORPAY_WEBHOOK_SECRET", "dummy_webhook_secret")
    is_sandbox = getattr(settings, "PAYMENTS_SANDBOX_MODE", True)

    # Allow mock signature ONLY in sandbox mode; strictly enforce HMAC-SHA256 in production
    if not (is_sandbox and signature == "mock_valid_webhook_signature"):
        expected = hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise ValueError("Invalid Razorpay webhook signature.")

    data = json.loads(payload_bytes.decode("utf-8"))
    event = data.get("event")

    if event in ("payment.captured", "order.paid"):
        payment_entity = data.get("payload", {}).get("payment", {}).get("entity", {})
        provider_payment_id = payment_entity.get("id")
        provider_order_id = payment_entity.get("order_id")
        amount = payment_entity.get("amount")

        payment = (
            Payment.objects.filter(provider_order_id=provider_order_id)
            .select_related("order")
            .first()
        )
        if not payment:
            logger.warning("Webhook received for unknown provider_order_id: %s", provider_order_id)
            return {"status": "ignored_unknown_order"}

        order = payment.order
        # Verify amount matches
        if amount and amount != order.total:
            logger.error(
                "Webhook amount mismatch for order %s: gateway %s vs order %s",
                order.order_no,
                amount,
                order.total,
            )
            return {"status": "amount_mismatch"}

        # Perform idempotent confirmation (webhook HMAC signature already verified above)
        return verify_and_capture_payment(
            order=order,
            provider_order_id=provider_order_id,
            provider_payment_id=provider_payment_id,
            method=payment_entity.get("method", "upi"),
            webhook_verified=True,
        )

    return {"status": "received", "event": event}


@transaction.atomic
def initiate_order_refund(
    order: Order, amount: Optional[int] = None, return_request=None, reason: str = ""
) -> Refund:
    """Dispatches a refund request to gateway and records Refund ledger row."""
    payment = order.payments.filter(status=PaymentRecordStatus.CAPTURED).first()
    if not payment:
        raise ValueError(f"No captured payment found for order {order.order_no}.")

    refund_amount = amount or order.total
    gateway = get_payment_gateway()
    gateway_res = gateway.refund(
        payment_id=payment.provider_payment_id or "dummy",
        amount_paise=refund_amount,
        notes=reason,
    )

    refund = Refund.objects.create(
        payment=payment,
        order=order,
        return_request=return_request,
        amount=refund_amount,
        status=RefundStatus.PROCESSED,
        provider_refund_id=gateway_res.get("id"),
        reason=reason,
    )

    # Update order payment status
    if refund_amount >= order.total:
        order.payment_status = PaymentStatus.REFUNDED
    else:
        order.payment_status = PaymentStatus.PARTIALLY_REFUNDED
    order.save(update_fields=["payment_status"])

    return refund
