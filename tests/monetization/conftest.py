"""
Monetization Domain Test Configuration
======================================
Fixtures for testing monetization, billing models, security fail-closed policies,
credential rotation, and deployment orchestrator.
"""

import os
import pytest
from decimal import Decimal
from monetization_models import SubscriptionTier, BillingModel
from monetization_manager import MonetizationManager


@pytest.fixture
def mock_dev_env(monkeypatch):
    """Fixture ensuring environment is set to development for tests."""
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("API_KEY_SIGNING_SECRET", "dev_signing_secret_do_not_use_in_prod_987654321")
    monkeypatch.setenv("WEBHOOK_HMAC_KEY", "dev_webhook_key_1234567890123456")


@pytest.fixture
def clean_monetization_manager():
    """Returns a fresh MonetizationManager instance for each test."""
    return MonetizationManager()


@pytest.fixture
def basic_subscription(clean_monetization_manager):
    """Fixture returning a pre-created Basic tier subscription."""
    sub, cred = clean_monetization_manager.create_subscription(
        "test_basic_user",
        SubscriptionTier.BASIC,
        BillingModel.SUBSCRIPTION,
    )
    return sub, cred
