"""Shared test configuration for authenticated API integration tests."""
import pytest


@pytest.fixture(autouse=True)
def configure_test_api_token(monkeypatch):
    # A deterministic test-only secret; production configuration is unchanged.
    monkeypatch.setenv("JARVIS_API_TOKEN", "test-token")
    monkeypatch.setenv("JARVIS_PAIRING_OWNER_TOKEN", "test-owner-token")
