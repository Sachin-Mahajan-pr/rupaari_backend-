"""Views for Search and Autocomplete."""

from rest_framework import permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from apps.catalog.serializers import ProductListSerializer
from apps.search.services import search_service


def _get_client_ip(request) -> str:
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "127.0.0.1")


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def search_view(request):
    """GET /api/v1/search?q=
    Returns matched products with saree synonym expansion and query analytics.
    """
    q = request.query_params.get("q", "").strip()
    user = request.user if request.user.is_authenticated else None
    ip = _get_client_ip(request)

    results = search_service.search(query=q, user=user, ip=ip)
    serializer = ProductListSerializer(results, many=True)
    return Response(
        {
            "query": q,
            "count": len(results),
            "results": serializer.data,
        }
    )


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def suggest_view(request):
    """GET /api/v1/search/suggest?q=
    Returns fast auto-complete suggestions.
    """
    q = request.query_params.get("q", "").strip()
    suggestions = search_service.suggest(query=q)
    return Response(
        {
            "query": q,
            "suggestions": suggestions,
        }
    )
