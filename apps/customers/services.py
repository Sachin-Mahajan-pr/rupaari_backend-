"""Customer business logic: Addresses, Wishlist, Consent, and DPDP compliance."""

import logging
from typing import Any, Dict

from django.utils import timezone

from apps.accounts.models import User
from apps.customers.models import Address, ConsentRecord, DeletionRequest, Wishlist

logger = logging.getLogger(__name__)


def export_customer_data(user: User) -> Dict[str, Any]:
    """Assembles all personal data associated with a user for DPDP export compliance."""
    addresses = [
        {
            "name": addr.name,
            "phone": addr.phone,
            "line1": addr.line1,
            "line2": addr.line2,
            "landmark": addr.landmark,
            "city": addr.city,
            "state": addr.state,
            "pincode": addr.pincode,
            "country": addr.country,
            "type": addr.type,
            "is_default": addr.is_default,
        }
        for addr in Address.objects.filter(user=user)
    ]

    wishlist = [
        {
            "product_id": str(w.product.id),
            "product_title": w.product.title,
            "product_slug": w.product.slug,
            "added_at": w.created_at.isoformat(),
        }
        for w in Wishlist.objects.filter(user=user).select_related("product")
    ]

    consents = [
        {
            "purpose": c.purpose,
            "granted": c.granted,
            "source": c.source,
            "created_at": c.created_at.isoformat(),
        }
        for c in ConsentRecord.objects.filter(user=user)
    ]

    orders_data = []
    try:
        from apps.orders.models import Order

        orders = Order.objects.filter(user=user).prefetch_related("items")
        for ord in orders:
            orders_data.append(
                {
                    "order_no": ord.order_no,
                    "status": ord.status,
                    "total_in_rupees": ord.total / 100.0,
                    "placed_at": (
                        ord.placed_at.isoformat() if ord.placed_at else ord.created_at.isoformat()
                    ),
                    "items": [
                        {
                            "sku": itm.sku,
                            "title": itm.title_snapshot,
                            "qty": itm.qty,
                            "unit_price": itm.unit_price / 100.0,
                        }
                        for itm in ord.items.all()
                    ],
                }
            )
    except Exception as e:
        logger.warning("Could not export orders for user %s: %s", user.id, e)

    return {
        "profile": {
            "id": str(user.id),
            "phone": user.phone,
            "email": user.email,
            "full_name": user.full_name,
            "marketing_consent": user.marketing_consent,
            "consent_at": user.consent_at.isoformat() if user.consent_at else None,
            "joined_at": user.created_at.isoformat(),
        },
        "addresses": addresses,
        "wishlist": wishlist,
        "consent_audit": consents,
        "order_history": orders_data,
        "export_generated_at": timezone.now().isoformat(),
    }


def request_dpdp_deletion(user: User, reason: str = "") -> DeletionRequest:
    """Logs a DPDP Act Right to Erasure request."""
    return DeletionRequest.objects.create(user=user, reason=reason, status="pending")


def anonymize_customer(user: User):
    """Executes DPDP erasure: wipes PII while preserving anonymized sales logs for GST audits."""
    anonymized_id = f"anonymized_{user.id.hex[:8]}"
    user.phone = f"+9199000{user.id.hex[:5]}"
    user.email = f"{anonymized_id}@erased.invalid"
    user.full_name = "Anonymized Shopper"
    user.marketing_consent = False
    user.is_active = False
    user.save(update_fields=["phone", "email", "full_name", "marketing_consent", "is_active"])

    # Anonymize addresses
    Address.objects.filter(user=user).update(
        name="Anonymized",
        phone=user.phone,
        line1="Anonymized address per DPDP request",
        line2="",
        landmark="",
    )

    # Clear wishlist and sessions
    Wishlist.objects.filter(user=user).delete()
    user.sessions.all().update(is_active=False)
