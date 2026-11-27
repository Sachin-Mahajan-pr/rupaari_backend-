"""Views for Marketing, Newsletter, and Contact Inquiries."""

from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.notifications.services import subscribe_newsletter


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def newsletter_subscribe_view(request):
    """POST /api/v1/newsletter"""
    email = request.data.get("email")
    phone = request.data.get("phone")
    source = request.data.get("source", "website_footer")

    if not email and not phone:
        return Response(
            {
                "code": "missing_contact",
                "message": "Either email or phone is required to subscribe.",
                "details": None,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    subscriber = subscribe_newsletter(email=email, phone=phone, source=source)
    return Response(
        {
            "status": "subscribed",
            "email": subscriber.email,
            "phone": subscriber.phone,
            "message": "Thank you for joining the RUPAARI circle. Welcome offer code: RUPAARI10",
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def contact_inquiry_view(request):
    """POST /api/v1/contact"""
    request.data.get("name", "")
    phone_or_email = request.data.get("contact", "")
    message = request.data.get("message", "")

    if not phone_or_email or not message:
        return Response(
            {
                "code": "missing_fields",
                "message": "Contact and message are required.",
                "details": None,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # In production, dispatch alert to staff
    return Response(
        {
            "status": "received",
            "message": "We have received your message. Our saree specialist will reach out within 1 business hour.",
        },
        status=status.HTTP_200_OK,
    )
