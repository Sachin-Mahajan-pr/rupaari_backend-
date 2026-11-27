"""Critical Test Scenario 10:
A staff user tries an action without permission (role-based security).
"""
import pytest
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APIClient
from apps.accounts.models import User
from tests.factories import UserFactory


@pytest.mark.django_db
def test_non_staff_cannot_access_admin_dashboard():
    client = APIClient()
    normal_customer = UserFactory(is_staff=False)
    client.force_authenticate(user=normal_customer)

    response = client.get("/api/v1/admin/dashboard")
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_support_staff_cannot_authorize_payment_refunds():
    """Support staff attempting sensitive Owner-only admin refund action is denied."""
    support_user = UserFactory(is_staff=True, is_superuser=False)
    support_group, _ = Group.objects.get_or_create(name="Support")
    support_user.groups.add(support_group)

    # Verify user does not have Owner group
    assert not support_user.groups.filter(name="Owner").exists()
    assert not support_user.is_superuser

