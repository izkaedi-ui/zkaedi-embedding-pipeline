import math
import os
import sys
import json
import asyncio
import threading
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import pytest

from monetization_models import (
    SubscriptionTier,
    BillingModel,
    SubscriptionStatus,
    LedgerEntryType,
    MAX_PROVIDER_REFERENCE_LENGTH,
    utc_now,
    PricingTier,
    IssuedCredential,
    Subscription,
    UsageEvent,
    LedgerEntry,
)
from monetization_security import (
    get_signing_secret,
    get_webhook_secret,
    issue_machine_credential,
    hash_credential,
    verify_credential,
    generate_webhook_signature,
    verify_webhook_signature,
    sanitize_for_logging,
)
from monetization_manager import MonetizationManager
from deployment_contracts import (
    CascadeSystemAdapter,
    create_system_adapter,
)
from MONETIZED_PRODUCTION_DEPLOY import MonetizedProductionDeployer, main as deploy_main


# =====================================================================
# 1. SECURITY MODULE TESTS
# =====================================================================

def test_get_signing_secret_production_missing_raises(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("API_KEY_SIGNING_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="API_KEY_SIGNING_SECRET environment variable is missing"):
        get_signing_secret()


def test_get_signing_secret_production_known_default_raises(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("API_KEY_SIGNING_SECRET", "universal_faucet_secret_key_2024")
    with pytest.raises(RuntimeError, match="known insecure default"):
        get_signing_secret()


def test_get_signing_secret_production_too_short_raises(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("API_KEY_SIGNING_SECRET", "short_key_123")
    with pytest.raises(RuntimeError, match="under minimum 32 characters"):
        get_signing_secret()


def test_get_signing_secret_production_valid(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("API_KEY_SIGNING_SECRET", "a_valid_production_secret_that_is_long_enough_1234567")
    secret = get_signing_secret()
    assert secret == "a_valid_production_secret_that_is_long_enough_1234567"


def test_get_signing_secret_dev_fallback(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.delenv("API_KEY_SIGNING_SECRET", raising=False)
    secret = get_signing_secret()
    assert secret == "dev_signing_secret_do_not_use_in_prod_987654321"


def test_get_webhook_secret_production_missing_raises(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("PAYMENT_WEBHOOK_SECRET", raising=False)
    monkeypatch.delenv("WEBHOOK_HMAC_KEY", raising=False)
    with pytest.raises(RuntimeError, match="PAYMENT_WEBHOOK_SECRET environment variable is missing"):
        get_webhook_secret()


def test_get_webhook_secret_explicit_override():
    secret = get_webhook_secret("my_custom_override_secret")
    assert secret == "my_custom_override_secret"


def test_webhook_signature_generation_and_verification():
    payload = b'{"event": "invoice.payment_succeeded"}'
    secret = "test_webhook_secret_key_123"
    sig = generate_webhook_signature(payload, secret)
    assert isinstance(sig, str)
    assert len(sig) == 64
    assert verify_webhook_signature(payload, sig, secret) is True
    assert verify_webhook_signature(payload, "invalid_signature", secret) is False


def test_sanitize_for_logging_recursive():
    raw_data = {
        "user_id": "usr_123",
        "api_key": "uf_live_abcdef1234567890",
        "non_string_secret": 12345,
        "nested_dict": {
            "bearer_token": "secret_token_val",
            "normal_field": "hello",
        },
        "nested_list": [
            {"password": "my_password_123"},
            "regular_string",
        ],
    }
    sanitized = sanitize_for_logging(raw_data)
    assert sanitized["user_id"] == "usr_123"
    assert sanitized["api_key"] == "[REDACTED]"
    assert sanitized["non_string_secret"] == "[REDACTED_NON_STRING_SECRET]"
    assert sanitized["nested_dict"]["bearer_token"] == "[REDACTED]"
    assert sanitized["nested_dict"]["normal_field"] == "hello"
    assert sanitized["nested_list"][0]["password"] == "[REDACTED]"


# =====================================================================
# 2. DOMAIN MODELS TESTS
# =====================================================================

def test_models_repr_and_json_serialization():
    cred = issue_machine_credential()
    assert isinstance(cred, IssuedCredential)
    assert cred.raw_secret not in repr(cred)
    assert cred.prefix in repr(cred)

    now = utc_now()
    sub = Subscription(
        subscription_id="sub_123",
        user_id="usr_123",
        tier=SubscriptionTier.PRO,
        billing_model=BillingModel.HYBRID,
        status=SubscriptionStatus.ACTIVE,
        created_at=now,
        billing_period_start=now,
        billing_period_end=now + timedelta(days=30),
        credential_id=cred.credential_id,
        secret_hash=cred.secret_hash,
        prefix=cred.prefix,
        is_revoked=True,
        revoked_at=now,
    )
    repr_sub = repr(sub)
    assert "sub_123" in repr_sub
    assert cred.raw_secret not in repr_sub

    json_sub = sub.to_json_dict()
    assert json_sub["subscription_id"] == "sub_123"
    assert json_sub["is_revoked"] is True
    assert json_sub["revoked_at"] == now.isoformat()

    entry = LedgerEntry(
        entry_id="led_123",
        subscription_id="sub_123",
        tier=SubscriptionTier.PRO,
        amount_usd=Decimal("99.99"),
        currency="USD",
        entry_type=LedgerEntryType.INVOICE_PAID,
        provider_reference="ref_001",
        occurred_at=now,
    )
    json_entry = entry.to_json_dict()
    assert json_entry["amount_usd"] == "99.99"
    assert json_entry["entry_type"] == "invoice_paid"


# =====================================================================
# 3. MONETIZATION MANAGER TESTS
# =====================================================================

def test_calculate_usage_revenue():
    manager = MonetizationManager()
    assert manager.calculate_usage_revenue(0, SubscriptionTier.BASIC) == Decimal("0.00")
    assert manager.calculate_usage_revenue(-5, SubscriptionTier.BASIC) == Decimal("0.00")
    assert manager.calculate_usage_revenue(1000, SubscriptionTier.BASIC) == Decimal("1.00")
    assert manager.calculate_usage_revenue(1000, SubscriptionTier.PRO) == Decimal("0.80")
    assert manager.calculate_usage_revenue(1000, SubscriptionTier.ENTERPRISE) == Decimal("0.60")


def test_authorize_and_reserve_expired_period(clean_monetization_manager):
    sub, _ = clean_monetization_manager.create_subscription("usr_exp", SubscriptionTier.BASIC, BillingModel.SUBSCRIPTION)
    # Set billing_period_end in the past
    sub.billing_period_end = utc_now() - timedelta(days=1)

    with pytest.raises(PermissionError, match="billing_period_expired"):
        clean_monetization_manager.track_usage(sub.subscription_id, "error_handler", 1, 1.0, 0)


def test_record_payment_event_validations(clean_monetization_manager):
    sub, _ = clean_monetization_manager.create_subscription("usr_pay", SubscriptionTier.PRO, BillingModel.HYBRID)

    # Non-existent subscription
    with pytest.raises(KeyError, match="non-existent subscription"):
        clean_monetization_manager.record_payment_event("missing_sub_id", Decimal("10.00"), "ref_missing")

    # Non-Decimal amount
    with pytest.raises(TypeError, match="amount_usd must be a Decimal instance"):
        clean_monetization_manager.record_payment_event(sub.subscription_id, 10.00, "ref_float")  # type: ignore

    # Non-positive or NaN Decimal
    with pytest.raises(ValueError, match="amount_usd must be finite and positive"):
        clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("-10.00"), "ref_neg")

    # Empty provider reference
    with pytest.raises(ValueError, match="provider_reference is required"):
        clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("10.00"), "   ")

    # Exceed max provider reference length
    with pytest.raises(ValueError, match="exceeds maximum allowed length"):
        clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("10.00"), "x" * (MAX_PROVIDER_REFERENCE_LENGTH + 1))

    # Unsupported currency
    with pytest.raises(ValueError, match="only USD currency is supported"):
        clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("10.00"), "ref_eur", currency="EUR")

    # Invalid string event type
    with pytest.raises(ValueError, match="unsupported payment event type"):
        clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("10.00"), "ref_bad_evt", event_type="bad_type")

    # Internal usage_charge type via external payment interface
    with pytest.raises(ValueError, match="internal event type"):
        clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("10.00"), "ref_internal", event_type=LedgerEntryType.USAGE_CHARGE)


def test_payment_idempotency_matching_and_conflicting(clean_monetization_manager):
    sub, _ = clean_monetization_manager.create_subscription("usr_pay_idemp", SubscriptionTier.PRO, BillingModel.HYBRID)

    # First event
    entry1 = clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("99.99"), "ref_unique_100")
    # Duplicate with string event_type
    entry2 = clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("99.99"), "ref_unique_100", event_type="invoice_paid")
    assert entry1.entry_id == entry2.entry_id

    # Duplicate with conflicting amount
    with pytest.raises(ValueError, match="Idempotency conflict"):
        clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("49.99"), "ref_unique_100")


def test_usage_idempotency_conflicting_payload(clean_monetization_manager):
    sub, _ = clean_monetization_manager.create_subscription("usr_usage_idemp", SubscriptionTier.PRO, BillingModel.HYBRID)

    clean_monetization_manager.track_usage(sub.subscription_id, "error_handler", 100, 10.0, 0, event_id="evt_u_1")
    # Duplicate matching
    assert clean_monetization_manager.track_usage(sub.subscription_id, "error_handler", 100, 10.0, 0, event_id="evt_u_1") is True

    # Duplicate with conflicting operations count
    with pytest.raises(ValueError, match="Idempotency conflict"):
        clean_monetization_manager.track_usage(sub.subscription_id, "error_handler", 200, 10.0, 0, event_id="evt_u_1")


def test_get_revenue_report_adjustments(clean_monetization_manager):
    sub, _ = clean_monetization_manager.create_subscription("usr_rev", SubscriptionTier.PRO, BillingModel.HYBRID)
    clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("100.00"), "ref_rev_1", event_type=LedgerEntryType.INVOICE_PAID)
    clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("20.00"), "ref_rev_2", event_type=LedgerEntryType.REFUND)
    clean_monetization_manager.record_payment_event(sub.subscription_id, Decimal("10.00"), "ref_rev_3", event_type=LedgerEntryType.CREDIT_APPLIED)
    clean_monetization_manager.track_usage(sub.subscription_id, "error_handler", 1000, 10.0, 0, event_id="evt_rev_usage")

    report = clean_monetization_manager.get_revenue_report()
    # 100.00 (invoice) - 20.00 (refund) - 10.00 (credit) + 0.80 (usage) = 70.80
    assert report["total_revenue"] == "70.80"
    assert report["confirmed_invoice_revenue"] == "100.00"
    assert report["usage_revenue"] == "0.80"


# =====================================================================
# 4. DEPLOYMENT CONTRACTS TESTS
# =====================================================================

class ComponentSync:
    def __init__(self):
        self.active = False
    def initialize(self):
        self.active = True
    def health_check(self):
        return {"status": "healthy", "custom": True}
    def shutdown(self):
        self.active = False


class ComponentAsync:
    def __init__(self):
        self.active = False
    async def initialize(self):
        self.active = True
    async def health_check(self):
        return {"status": "healthy"}
    async def shutdown(self):
        self.active = False


class ComponentThrowing:
    def initialize(self):
        pass
    def health_check(self):
        raise RuntimeError("Health check internal explosion")
    def shutdown(self):
        pass


@pytest.mark.asyncio
async def test_adapter_sync_and_async_execution():
    adapter_sync = create_system_adapter("sync_sys", ComponentSync)
    await adapter_sync.initialize()
    health_sync = await adapter_sync.health_check()
    assert health_sync["status"] == "healthy"
    assert health_sync["custom"] is True
    await adapter_sync.shutdown()

    adapter_async = create_system_adapter("async_sys", ComponentAsync)
    await adapter_async.initialize()
    health_async = await adapter_async.health_check()
    assert health_async["status"] == "healthy"
    await adapter_async.shutdown()


@pytest.mark.asyncio
async def test_adapter_health_check_uninitialized_and_exception():
    adapter = create_system_adapter("throw_sys", ComponentThrowing)
    # Check health before initialization
    h_uninit = await adapter.health_check()
    assert h_uninit["status"] == "unhealthy"
    assert h_uninit["reason"] == "not_initialized"

    await adapter.initialize()
    h_err = await adapter.health_check()
    assert h_err["status"] == "unhealthy"
    assert "Health check internal explosion" in h_err["reason"]


def test_create_system_adapter_production_fake_prohibited(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    with pytest.raises(RuntimeError, match="Fake/Mock component.*is strictly prohibited"):
        create_system_adapter("test_prod_fake", ComponentSync, is_fake=True)


def test_create_system_adapter_constructor_failure():
    def broken_factory():
        raise ValueError("Factory initialization error")

    with pytest.raises(RuntimeError, match="Constructor failed for system"):
        create_system_adapter("broken_sys", broken_factory)


# =====================================================================
# 5. PRODUCTION DEPLOYER TESTS
# =====================================================================

@pytest.mark.asyncio
async def test_deployer_dev_mode_with_fake_opt_in(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "true")

    deployer = MonetizedProductionDeployer()
    report = await deployer.deploy_all_cascade_systems(seed_demo=True)

    assert report["deployment_summary"]["lifecycle_checks_passed"] is True
    assert report["deployment_summary"]["successful_deployments"] == 7
    assert report["monetization_status"]["subscription_count"] == 3


@pytest.mark.asyncio
async def test_deployer_transitive_dependency_error(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "true")

    deployer = MonetizedProductionDeployer()

    import importlib
    orig_import = importlib.import_module

    def bad_import(name, package=None):
        if name == "cascade_error_handler":
            err = ModuleNotFoundError("No module named 'missing_redis_pkg'")
            err.name = "missing_redis_pkg"
            raise err
        return orig_import(name, package)

    monkeypatch.setattr(importlib, "import_module", bad_import)

    report = await deployer.deploy_all_cascade_systems()
    assert report["deployment_summary"]["lifecycle_checks_passed"] is False
    assert "missing_redis_pkg" in report["deployment_summary"]["primary_failure"]


@pytest.mark.asyncio
async def test_deployer_main_cli_entry(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "true")
    monkeypatch.setattr(sys, "argv", ["MONETIZED_PRODUCTION_DEPLOY.py", "--seed-demo"])

    report = await deploy_main()
    assert report["deployment_summary"]["successful_deployments"] == 7
