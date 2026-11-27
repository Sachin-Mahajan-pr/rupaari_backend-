"""Contract test verifying OpenAPI 3 schema validity."""

from pathlib import Path

import pytest
from django.conf import settings
from drf_spectacular.generators import SchemaGenerator


@pytest.mark.django_db
def test_openapi_schema_generation():
    """Generates schema in-memory and verifies that essential API endpoints and components exist."""
    generator = SchemaGenerator(
        title=settings.SPECTACULAR_SETTINGS.get("TITLE", "RUPAARI API"),
        description=settings.SPECTACULAR_SETTINGS.get("DESCRIPTION", ""),
        version=settings.SPECTACULAR_SETTINGS.get("VERSION", "1.0.0"),
    )
    schema = generator.get_schema(request=None, public=True)
    assert schema is not None
    assert "paths" in schema

    paths = schema["paths"]
    # Check storefront paths exist in contract
    assert any("/api/v1/products" in p for p in paths)
    assert any("/api/v1/checkout/start" in p for p in paths)
    assert any("/api/v1/payments/verify" in p for p in paths)
    assert any("/api/v1/bag" in p for p in paths)
    assert any("/api/v1/search" in p for p in paths)

    # Check committed schema file exists
    schema_file = Path("docs/openapi_schema.yaml")
    assert schema_file.exists(), "Committed openapi_schema.yaml must exist."
    assert schema_file.stat().st_size > 1000
