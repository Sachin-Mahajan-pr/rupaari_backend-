import pytest


@pytest.fixture(autouse=True)
def setup_test_settings(settings):
    """Ensure testing environment flags are active."""
    settings.TESTING = True
    settings.DEBUG = False

