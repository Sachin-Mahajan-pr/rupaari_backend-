"""Staff roles and permissions definition for RUPAARI."""
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

STAFF_ROLES = [
    "Owner",
    "Manager",
    "Catalogue",
    "Operations",
    "Support",
    "Marketing",
    "Finance",
]


def setup_staff_roles():
    """Idempotently creates the 7 standard RUPAARI staff groups."""
    groups = {}
    for role_name in STAFF_ROLES:
        group, _ = Group.objects.get_or_create(name=role_name)
        groups[role_name] = group

    # Assign broad or granular permissions if models exist
    return groups

