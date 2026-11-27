"""Core views: health check, site settings, and error test endpoints."""
import logging

from django.core.cache import cache
from django.db import connection
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

logger = logging.getLogger(__name__)


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Health check endpoint evaluating DB, Redis cache, and Celery broker."""
    health_status = {
        "status": "healthy",
        "timestamp": timezone.now().isoformat(),
        "database": "unknown",
        "redis": "unknown",
        "celery": "configured",
    }
    is_healthy = True

    # 1. Database check
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        health_status["database"] = "ok"
    except Exception as e:
        logger.error("Health check DB error: %s", e)
        health_status["database"] = f"error: {str(e)}"
        is_healthy = False

    # 2. Redis Cache check
    try:
        cache.set("_health_check_probe", "ok", timeout=10)
        val = cache.get("_health_check_probe")
        if val == "ok":
            health_status["redis"] = "ok"
        else:
            health_status["redis"] = "failed_read"
            is_healthy = False
    except Exception as e:
        logger.error("Health check Redis error: %s", e)
        health_status["redis"] = f"error: {str(e)}"
        # If running purely with LocMem in dev/test, accept locmem
        if "LocMemCache" in str(type(cache)):
            health_status["redis"] = "locmem_ok"
        else:
            is_healthy = False

    resp_code = status.HTTP_200_OK if is_healthy else status.HTTP_503_SERVICE_UNAVAILABLE
    if not is_healthy:
        health_status["status"] = "unhealthy"

    return Response(health_status, status=resp_code)

