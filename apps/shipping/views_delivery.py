"""Views for delivery checks and serviceability."""

from rest_framework import permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.shipping.services import check_delivery


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def delivery_check_view(request):
    """GET /api/v1/delivery/check?pincode=&product="""
    pincode = request.query_params.get("pincode", "")
    product = request.query_params.get("product")
    result = check_delivery(pincode=pincode, product_slug=product)
    return Response(result)
