"""Custom back-office admin APIs for staff."""

import secrets

from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.orders.models import Order, OrderStatus
from apps.reports.services import get_dashboard_summary
from apps.shipping.services import create_order_shipment


class IsStaffUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


@api_view(["GET"])
@permission_classes([IsStaffUser])
def admin_dashboard_view(request):
    """GET /api/v1/admin/dashboard"""
    metrics = get_dashboard_summary()
    return Response(metrics)


@api_view(["POST"])
@permission_classes([IsStaffUser])
def admin_bulk_shipments_view(request):
    """POST /api/v1/admin/shipments/bulk
    Generates AWBs and shipping labels for all orders currently in PACKED state.
    """
    order_ids = request.data.get("order_ids")
    if order_ids:
        packed_orders = Order.objects.filter(id__in=order_ids, status=OrderStatus.PACKED)
    else:
        packed_orders = Order.objects.filter(status=OrderStatus.PACKED)

    created_shipments = []
    for order in packed_orders:
        shipment = create_order_shipment(order, actor=request.user)
        created_shipments.append(
            {
                "order_no": order.order_no,
                "awb": shipment.awb,
                "courier": shipment.courier,
            }
        )

    return Response(
        {
            "status": "success",
            "count": len(created_shipments),
            "shipments": created_shipments,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsStaffUser])
def admin_signed_upload_view(request):
    """POST /api/v1/admin/media/signed-upload
    Returns signed S3 upload parameters or local upload URL.
    """
    file_name = request.data.get("file_name", "saree_image.jpg")
    request.data.get("content_type", "image/jpeg")

    unique_key = f"catalog/uploads/{secrets.token_hex(8)}_{file_name}"
    # In local development or S3
    return Response(
        {
            "upload_url": f"/media/{unique_key}",
            "file_key": unique_key,
            "fields": {},
        }
    )
