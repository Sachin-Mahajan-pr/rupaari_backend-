"""Views for Personal Saree Stylist Consultation booking."""

from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.consultations.models import ConsultationBooking


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def consultation_booking_view(request):
    """POST /api/v1/consultations"""
    user = request.user if request.user.is_authenticated else None
    data = request.data

    name = data.get("name") or data.get("customer_name")
    phone = data.get("phone")
    if not name or not phone:
        return Response(
            {
                "code": "missing_fields",
                "message": "Name and phone are required for consultation bookings.",
                "details": None,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    preferred_slot = data.get("preferred_slot")
    occasion = data.get("occasion", "Wedding / Festive")
    budget_range = data.get("budget_range", "₹25,000 - ₹50,000")

    booking = ConsultationBooking.objects.create(
        user=user,
        customer_name=name,
        phone=phone,
        email=data.get("email", ""),
        preferred_slot=preferred_slot if preferred_slot else None,
        channel=data.get("channel", "whatsapp_video"),
        occasion=occasion,
        budget_range=budget_range,
        notes=data.get("notes", ""),
    )

    return Response(
        {
            "status": "booked",
            "booking_id": str(booking.id),
            "message": "Your styling consultation request is received. Our lead saree curator will confirm your appointment via WhatsApp.",
        },
        status=status.HTTP_201_CREATED,
    )
