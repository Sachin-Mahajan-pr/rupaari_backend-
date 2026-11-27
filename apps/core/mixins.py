"""Idempotency mixin for DRF viewsets and API views."""

import hashlib

from rest_framework import status
from rest_framework.response import Response

from apps.core.models import IdempotencyKey


class IdempotencyMixin:
    """Enforces and handles Idempotency-Key headers on mutating endpoints.

    If the key exists and request_hash matches, returns the cached response.
    If the key exists with a different request_hash, raises HTTP 422 Unprocessable Entity.
    """

    def initial(self, request, *args, **kwargs):
        if hasattr(super(), "initial"):
            super().initial(request, *args, **kwargs)
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            key = request.headers.get("Idempotency-Key") or request.META.get("HTTP_IDEMPOTENCY_KEY")
            if not key:
                # If the endpoint enforces idempotency, raise error
                if getattr(self, "require_idempotency_key", False):
                    from rest_framework.exceptions import ValidationError

                    raise ValidationError(
                        {
                            "idempotency_key": [
                                "The Idempotency-Key header is required for this operation."
                            ]
                        }
                    )
            self.idempotency_key = key
        else:
            self.idempotency_key = None

    def handle_idempotent_request(self, request, view_func, *args, **kwargs):
        key = getattr(self, "idempotency_key", None)
        if not key:
            return view_func(request, *args, **kwargs)

        user = request.user if request.user.is_authenticated else None
        endpoint = request.path

        # Calculate request hash
        raw_body = getattr(request, "_request", request).body
        hasher = hashlib.sha256()
        hasher.update(raw_body or b"")
        hasher.update(endpoint.encode())
        if user:
            hasher.update(str(user.id).encode())
        request_hash = hasher.hexdigest()

        # Check existing key
        existing = IdempotencyKey.objects.filter(key=key).first()
        if existing:
            if existing.request_hash != request_hash:
                return Response(
                    {
                        "code": "idempotency_conflict",
                        "message": "Idempotency-Key was already used with different request parameters.",
                        "details": None,
                    },
                    status=status.HTTP_422_UNPROCESSABLE_ENTITY,
                )
            # Return cached response
            return Response(existing.response_body, status=existing.response_code)

        # Execute view
        response = view_func(request, *args, **kwargs)

        # If response is successful, save idempotency record
        if 200 <= response.status_code < 300:
            try:
                data = response.data
                IdempotencyKey.objects.create(
                    key=key,
                    user=user,
                    endpoint=endpoint,
                    request_hash=request_hash,
                    response_code=response.status_code,
                    response_body=data,
                )
            except Exception:
                pass  # Do not fail request if idempotency key logging fails

        return response
