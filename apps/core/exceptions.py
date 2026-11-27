"""Custom exceptions and DRF exception handler for RUPAARI."""

import logging
from typing import Any, Dict, Optional

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class StockConflictError(APIException):
    """Raised when one-of-one stock or requested quantity is unavailable."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = (
        "The requested saree or variant is no longer available in the desired quantity."
    )
    default_code = "stock_conflict"

    def __init__(self, detail: Optional[str] = None, data: Optional[Dict[str, Any]] = None):
        super().__init__(detail=detail)
        self.data = data or {}


class PriceMismatchError(APIException):
    """Raised when bag item price differs from current catalogue price."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "Catalogue prices have changed. Please review your updated bag."
    default_code = "price_conflict"

    def __init__(self, detail: Optional[str] = None, data: Optional[Dict[str, Any]] = None):
        super().__init__(detail=detail)
        self.data = data or {}


class OrderStateTransitionError(APIException):
    """Raised when an illegal order lifecycle transition is attempted."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Illegal order state transition requested."
    default_code = "invalid_order_transition"


class CouponValidationError(APIException):
    """Raised when a coupon is expired, limit exceeded, or cart minimum not met."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Coupon is invalid or cannot be applied."
    default_code = "invalid_coupon"


def custom_exception_handler(exc: Exception, context: Dict[str, Any]) -> Optional[Response]:
    """Standardizes all DRF error responses into { code, message, details } format."""
    response = exception_handler(exc, context)

    if response is not None:
        error_code = getattr(exc, "default_code", "error")
        message = "An error occurred."
        details: Any = response.data

        if isinstance(response.data, dict):
            if "detail" in response.data:
                message = str(response.data["detail"])
                error_code = getattr(exc, "get_codes", lambda: error_code)()
                if isinstance(error_code, str):
                    pass
                elif isinstance(error_code, dict) and "detail" in error_code:
                    error_code = str(error_code["detail"])
            else:
                message = "Validation failed."
        elif isinstance(response.data, list):
            message = "Validation failed."

        payload = {
            "code": error_code,
            "message": message,
            "details": details,
        }

        # If custom exception has attached payload data (e.g. fresh stock/price data)
        if hasattr(exc, "data") and isinstance(exc.data, dict):
            payload["data"] = exc.data

        response.data = payload
        return response

    # Unhandled server errors (500)
    logger.exception("Unhandled server exception: %s", exc)
    return Response(
        {
            "code": "server_error",
            "message": "An internal server error occurred. Our engineering team has been notified.",
            "details": None,
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
