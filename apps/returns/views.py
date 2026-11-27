"""Views for customer returns and photo uploads."""
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.returns.models import ReturnRequest
from apps.returns.serializers import (
    ReturnRequestCreateSerializer,
    ReturnRequestDetailSerializer,
)
from apps.returns.services import create_return_request


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def order_return_create_view(request, order_id):
    """POST /api/v1/orders/{id}/returns"""
    serializer = ReturnRequestCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    return_obj = create_return_request(
        order_id=str(order_id),
        item_id=str(serializer.validated_data["item_id"]),
        return_type=serializer.validated_data["type"],
        desired_size=serializer.validated_data.get("desired_size", ""),
        reason_code=serializer.validated_data["reason_code"],
        notes=serializer.validated_data.get("notes", ""),
        photos=serializer.validated_data.get("photos", []),
        user=request.user,
    )
    return Response(ReturnRequestDetailSerializer(return_obj).data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def return_detail_view(request, return_id):
    """GET /api/v1/returns/{id}"""
    return_obj = get_object_or_404(ReturnRequest, id=return_id, order__user=request.user)
    return Response(ReturnRequestDetailSerializer(return_obj).data)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def return_photos_upload_view(request, return_id):
    """POST /api/v1/returns/{id}/photos"""
    return_obj = get_object_or_404(ReturnRequest, id=return_id, order__user=request.user)
    photo_urls = request.data.get("photos", [])
    if isinstance(photo_urls, list):
        current = return_obj.photos or []
        current.extend(photo_urls)
        return_obj.photos = current
        return_obj.save(update_fields=["photos"])
    return Response(ReturnRequestDetailSerializer(return_obj).data)

