"""
Shared pytest configuration and fixtures
"""
import os
import pytest

# Set test environment before any imports
os.environ["USE_SECRET_MANAGER"] = "false"
os.environ["ADMIN_PASSWORD"] = "test123"  # Test-only password

@pytest.fixture(scope="session", autouse=True)
def test_environment():
    """Configure test environment variables."""
    # Verify test environment is configured
    assert os.getenv("USE_SECRET_MANAGER") == "false"
    assert os.getenv("ADMIN_PASSWORD") is not None
    # PYTEST_CURRENT_TEST is set by pytest automatically, just check it exists
    assert os.getenv("PYTEST_CURRENT_TEST") is not None
    yield

@pytest.fixture
def test_credentials():
    """
    Test login credentials.
    NOT for production - test use only.
    """
    return {
        "email": "admin@module-a.com",
        "password": os.getenv("ADMIN_PASSWORD", "test123")
    }
