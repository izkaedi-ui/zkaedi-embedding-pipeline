import math
import os
import json
import asyncio
import pytest
from decimal import Decimal
from monetization_models import (
    SubscriptionTier,
    BillingModel,
    SubscriptionStatus,
    LedgerEntryType,
    MAX_PROVIDER_REFERENCE_LENGTH,
)
from monetization_security import (
    issue_machine_credential,
    verify_credential,
    get_signing_secret,
    get_webhook_secret,
    sanitize_for_logging,
)
from monetization_manager import MonetizationManager
from deployment_contracts import create_system_adapter, CascadeSystemAdapter
from MONETIZED_PRODUCTION_DEPLOY import MonetizedProductionDeployer


def test_production_environment_fails_closed_on_missing_secret(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("API_KEY_SIGNING_SECRET", raising=False)

    with pytest.raises(RuntimeError, match="API_KEY_SIGNING_SECRET environment variable is missing"):
        get_signing_secret()


def test_payment_replay_with_same_payload_returns_existing_entry():
    manager = MonetizationManager()
    sub, cred = manager.create_subscription("user-1", SubscriptionTier.PRO, BillingModel.HYBRID)

    entry1 = manager.record_payment_event(sub.subscription_id, Decimal("99.99"), "ref_stripe_evt_100")
    entry2 = manager.record_payment_event(sub.subscription_id, Decimal("99.99"), "ref_stripe_evt_100")

    assert entry1.entry_id == entry2.entry_id
    assert manager.get_revenue_report()["total_revenue"] == "99.99"


def test_payment_reference_reuse_with_different_amount_is_rejected():
    manager = MonetizationManager()
    sub, cred = manager.create_subscription("user-1", SubscriptionTier.PRO, BillingModel.HYBRID)

    manager.record_payment_event(sub.subscription_id, Decimal("99.99"), "ref_stripe_evt_100")

    # Conflicting amount reuse must raise ValueError
    with pytest.raises(ValueError, match="Idempotency conflict"):
        manager.record_payment_event(sub.subscription_id, Decimal("49.99"), "ref_stripe_evt_100")


def test_payment_reference_reuse_across_subscriptions_is_rejected():
    manager = MonetizationManager()
    sub1, _ = manager.create_subscription("user-1", SubscriptionTier.PRO, BillingModel.HYBRID)
    sub2, _ = manager.create_subscription("user-2", SubscriptionTier.PRO, BillingModel.HYBRID)

    manager.record_payment_event(sub1.subscription_id, Decimal("99.99"), "ref_shared_evt_200")

    # Conflicting subscription_id reuse must raise ValueError
    with pytest.raises(ValueError, match="Idempotency conflict"):
        manager.record_payment_event(sub2.subscription_id, Decimal("99.99"), "ref_shared_evt_200")


def test_external_usage_charge_event_is_rejected():
    manager = MonetizationManager()
    sub, _ = manager.create_subscription("user-1", SubscriptionTier.BASIC, BillingModel.SUBSCRIPTION)

    # Attempting to record internal USAGE_CHARGE via record_payment_event must fail
    with pytest.raises(ValueError, match="internal event type"):
        manager.record_payment_event(
            sub.subscription_id,
            Decimal("10.00"),
            "ref_inj_001",
            event_type=LedgerEntryType.USAGE_CHARGE,
        )


def test_float_payment_amount_is_rejected():
    manager = MonetizationManager()
    sub, _ = manager.create_subscription("user-1", SubscriptionTier.BASIC, BillingModel.SUBSCRIPTION)

    with pytest.raises(TypeError, match="amount_usd must be a Decimal instance"):
        manager.record_payment_event(sub.subscription_id, 99.99, "ref_float_fail")  # type: ignore


def test_provider_reference_length_limit_enforced():
    manager = MonetizationManager()
    sub, _ = manager.create_subscription("user-1", SubscriptionTier.BASIC, BillingModel.SUBSCRIPTION)

    long_ref = "x" * (MAX_PROVIDER_REFERENCE_LENGTH + 1)
    with pytest.raises(ValueError, match="exceeds maximum allowed length"):
        manager.record_payment_event(sub.subscription_id, Decimal("10.00"), long_ref)


def test_usage_replay_with_different_operation_count_is_rejected():
    manager = MonetizationManager()
    sub, _ = manager.create_subscription("user-1", SubscriptionTier.PRO, BillingModel.HYBRID)

    manager.track_usage(sub.subscription_id, "error_handler", 100, 12.0, 0, event_id="evt_usage_10")

    # Conflicting payload reuse (different operation count) must raise ValueError
    with pytest.raises(ValueError, match="Idempotency conflict"):
        manager.track_usage(sub.subscription_id, "error_handler", 200, 12.0, 0, event_id="evt_usage_10")


def test_transitive_dependency_failure_never_uses_fake(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "true")
    deployer = MonetizedProductionDeployer()

    import importlib
    orig_import = importlib.import_module

    def fake_import(name, package=None):
        if name == "cascade_error_handler":
            err = ModuleNotFoundError("No module named 'redis'")
            err.name = "redis"
            raise err
        return orig_import(name, package)

    monkeypatch.setattr(importlib, "import_module", fake_import)

    with pytest.raises(RuntimeError, match="exists but transitive dependency 'redis' is missing"):
        deployer._instantiate_system("error_handler", "cascade_error_handler", "CascadeErrorHandler")


@pytest.mark.asyncio
async def test_async_deployment_lifecycle_and_provenance(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "true")
    deployer = MonetizedProductionDeployer()
    report = await deployer.deploy_all_cascade_systems(seed_demo=False)

    assert report["deployment_summary"]["lifecycle_checks_passed"] is True
    assert report["deployment_summary"]["is_production_release_eligible"] is False
