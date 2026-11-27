"""Views for Shopping Bag operations."""

from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.cart.services import (
    add_item_to_bag,
    apply_coupon,
    get_or_create_bag,
    merge_guest_bag,
    remove_bag_item,
    remove_coupon,
    revalidate_bag,
    update_bag_item,
)


def _get_bag_from_request(request):
    guest_token = request.headers.get("X-Guest-Token") or request.query_params.get("guest_token")
    user = request.user if request.user.is_authenticated else None
    return get_or_create_bag(user=user, guest_token=guest_token)


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def bag_view(request):
    """GET /api/v1/bag
    Revalidates stock, price and live status on every read.
    """
    bag = _get_bag_from_request(request)
    data = revalidate_bag(bag)
    return Response(data)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def bag_item_add_view(request):
    """POST /api/v1/bag/items"""
    bag = _get_bag_from_request(request)
    variant_id = request.data.get("variant_id") or request.data.get("variant")
    qty = int(request.data.get("qty", 1))
    gift_wrap = bool(request.data.get("gift_wrap", False))
    gift_message = request.data.get("gift_message", "")

    if not variant_id:
        return Response(
            {"code": "invalid_input", "message": "variant_id is required.", "details": None},
            status=status.HTTP_400_BAD_REQUEST,
        )

    add_item_to_bag(
        bag=bag,
        variant_id=variant_id,
        qty=qty,
        gift_wrap=gift_wrap,
        gift_message=gift_message,
    )
    return Response(revalidate_bag(bag), status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
@permission_classes([permissions.AllowAny])
def bag_item_detail_view(request, item_id):
    """PATCH /api/v1/bag/items/{id} and DELETE /api/v1/bag/items/{id}"""
    from apps.cart.models import BagItem

    bag = _get_bag_from_request(request)
    if request.method == "DELETE":
        removed = remove_bag_item(item_id, bag=bag)
        if not removed:
            return Response(
                {"code": "not_found", "message": "Bag item not found.", "details": None},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(revalidate_bag(bag))

    qty = request.data.get("qty")
    gift_wrap = request.data.get("gift_wrap")
    gift_message = request.data.get("gift_message")

    try:
        update_bag_item(
            item_id=item_id,
            qty=int(qty) if qty is not None else None,
            gift_wrap=bool(gift_wrap) if gift_wrap is not None else None,
            gift_message=str(gift_message) if gift_message is not None else None,
            bag=bag,
        )
    except BagItem.DoesNotExist:
        return Response(
            {"code": "not_found", "message": "Bag item not found.", "details": None},
            status=status.HTTP_404_NOT_FOUND,
        )
    return Response(revalidate_bag(bag))


@api_view(["POST", "DELETE"])
@permission_classes([permissions.AllowAny])
def bag_coupon_view(request):
    """POST /api/v1/bag/coupon and DELETE /api/v1/bag/coupon"""
    bag = _get_bag_from_request(request)
    if request.method == "DELETE":
        remove_coupon(bag)
        return Response(revalidate_bag(bag))

    code = request.data.get("code")
    if not code:
        return Response(
            {"code": "invalid_input", "message": "Coupon code is required.", "details": None},
            status=status.HTTP_400_BAD_REQUEST,
        )

    apply_coupon(bag, code)
    return Response(revalidate_bag(bag))


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def bag_merge_view(request):
    """POST /api/v1/bag/merge
    Merges guest bag into customer bag upon login.
    """
    guest_token = request.data.get("guest_token") or request.headers.get("X-Guest-Token")
    if not guest_token:
        return Response(
            {"code": "invalid_input", "message": "guest_token is required.", "details": None},
            status=status.HTTP_400_BAD_REQUEST,
        )

    merge_guest_bag(request.user, guest_token)
    user_bag = get_or_create_bag(user=request.user)
    return Response(revalidate_bag(user_bag))
