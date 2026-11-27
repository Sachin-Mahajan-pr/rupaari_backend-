"""Views for payment verification and gateway callbacks."""

from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.core.mixins import IdempotencyMixin
from apps.orders.models import Order
from apps.payments.services import (
    process_razorpay_webhook_payload,
    verify_and_capture_payment,
)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def payment_verify_view(request):
    """POST /api/v1/payments/verify
    Confirms payment via verified gateway signature.
    Requires Idempotency-Key header.
    """
    idempotency_handler = IdempotencyMixin()
    idempotency_handler.initial(request)

    def _execute(req):
        order_id = req.data.get("order_id")
        provider_order_id = req.data.get("razorpay_order_id") or req.data.get("provider_order_id")
        provider_payment_id = req.data.get("razorpay_payment_id") or req.data.get(
            "provider_payment_id"
        )
        signature = req.data.get("razorpay_signature") or req.data.get("signature")

        if not all([order_id, provider_order_id, provider_payment_id, signature]):
            return Response(
                {
                    "code": "missing_params",
                    "message": "order_id, razorpay_order_id, razorpay_payment_id, and signature are required.",
                    "details": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        order = get_object_or_404(Order, id=order_id)
        result = verify_and_capture_payment(
            order=order,
            provider_order_id=provider_order_id,
            provider_payment_id=provider_payment_id,
            signature=signature,
            method=req.data.get("method", "upi"),
        )
        return Response(result, status=status.HTTP_200_OK)

    return idempotency_handler.handle_idempotent_request(request, _execute)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def razorpay_webhook_view(request):
    """POST /api/v1/webhooks/razorpay
    Validates X-Razorpay-Signature header and processes payment events asynchronously or immediately.
    """
    signature = request.headers.get("X-Razorpay-Signature", "")
    if not signature:
        return Response({"error": "Missing signature header."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        raw_body = request.body
        res = process_razorpay_webhook_payload(payload_bytes=raw_body, signature=signature)
        return Response(res, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def shipping_webhook_view(request):
    """POST /api/v1/webhooks/shipping"""
    import hmac

    from django.conf import settings

    from apps.core.exceptions import OrderStateTransitionError

    # Verify webhook token in production if configured
    expected_token = getattr(settings, "SHIPPING_WEBHOOK_SECRET", "")
    if not getattr(settings, "SHIPPING_SANDBOX_MODE", True) and expected_token:
        provided_token = request.headers.get("X-Shipping-Webhook-Token", "")
        if not hmac.compare_digest(expected_token, provided_token):
            return Response(
                {"error": "Invalid shipping webhook token."}, status=status.HTTP_403_FORBIDDEN
            )

    # Handles courier tracking events from Shiprocket / Delhivery
    awb = request.data.get("awb")
    current_status = (request.data.get("current_status") or "").lower()

    if awb:
        from apps.orders.services import transition_order_status
        from apps.shipping.models import Shipment

        shipment = Shipment.objects.filter(awb=awb).select_related("order").first()
        if shipment:
            order = shipment.order
            target_status = None
            # NOTE: Check 'undelivered'/'failed' BEFORE 'delivered' because 'delivered' is a substring of 'undelivered'
            if "out for delivery" in current_status:
                target_status = "out_for_delivery"
            elif "undelivered" in current_status or "failed" in current_status:
                target_status = "delivery_failed"
            elif "rto" in current_status:
                target_status = "rto"
            elif "delivered" in current_status:
                target_status = "delivered"

            if target_status:
                try:
                    transition_order_status(
                        order=order, to_status=target_status, actor_type="courier", actor="webhook"
                    )
                except OrderStateTransitionError:
                    # Idempotent handling for duplicate or out-of-order courier callbacks
                    pass

    return Response({"status": "received"})


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def whatsapp_webhook_view(request):
    """POST /api/v1/webhooks/whatsapp"""
    return Response({"status": "received"})


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def cms_webhook_view(request):
    """POST /api/v1/webhooks/cms"""
    return Response({"status": "received"})
