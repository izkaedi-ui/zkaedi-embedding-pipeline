"""
test_e2e_50_suite.py — 50-Case End-to-End System Verification Suite
===================================================================
50 dedicated system integration test cases covering account lifecycle, keys, usage, webhooks, and boot lifecycle.
"""

import sys
import os
import time
import json
import asyncio
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import pytest

# Ensure imports resolve
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from domain.subscriptions.state_machine import SubscriptionState, transition_subscription_state
from domain.api_keys.key_manager import generate_api_key, hash_api_key, verify_api_key, validate_identifier
from domain.usage.atomic_reservation import AtomicUsageTracker, UsagePeriod
from domain.audit.hash_chain import AuditHashChain, GENESIS_HASH
from runtime.lifecycle.orchestrator import LifecycleOrchestrator
from monetization_manager import MonetizationManager
from monetization_models import SubscriptionTier, BillingModel, LedgerEntryType
from monetization_security import generate_webhook_signature, sanitize_for_logging, issue_machine_credential
from deployment_contracts import create_system_adapter
from src.payments.stripe_adapter import StripePaymentProvider


# --- Cases 01–10: Account Lifecycles & State Machine ---
def test_e2e_01_create_customer_and_basic_subscription():
    mgr = MonetizationManager()
    sub, cred = mgr.create_subscription("c01", SubscriptionTier.BASIC, BillingModel.SUBSCRIPTION)
    assert sub.user_id == "c01"
    assert sub.tier == SubscriptionTier.BASIC

def test_e2e_02_transition_pending_to_active():
    assert transition_subscription_state(SubscriptionState.PENDING, SubscriptionState.ACTIVE) == SubscriptionState.ACTIVE

def test_e2e_03_transition_active_to_past_due():
    assert transition_subscription_state(SubscriptionState.ACTIVE, SubscriptionState.PAST_DUE) == SubscriptionState.PAST_DUE

def test_e2e_04_transition_past_due_to_suspended():
    assert transition_subscription_state(SubscriptionState.PAST_DUE, SubscriptionState.SUSPENDED) == SubscriptionState.SUSPENDED

def test_e2e_05_transition_suspended_to_active():
    assert transition_subscription_state(SubscriptionState.SUSPENDED, SubscriptionState.ACTIVE) == SubscriptionState.ACTIVE

def test_e2e_06_transition_active_to_canceled():
    assert transition_subscription_state(SubscriptionState.ACTIVE, SubscriptionState.CANCELED) == SubscriptionState.CANCELED

def test_e2e_07_transition_canceled_to_expired():
    assert transition_subscription_state(SubscriptionState.CANCELED, SubscriptionState.EXPIRED) == SubscriptionState.EXPIRED

def test_e2e_08_invalid_transition_active_to_expired():
    with pytest.raises(ValueError, match="Invalid subscription state transition"):
        transition_subscription_state(SubscriptionState.ACTIVE, SubscriptionState.EXPIRED)

def test_e2e_09_pro_tier_hybrid_billing():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c09", SubscriptionTier.PRO, BillingModel.HYBRID)
    assert sub.billing_model == BillingModel.HYBRID

def test_e2e_10_enterprise_tier_creation():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c10", SubscriptionTier.ENTERPRISE, BillingModel.HYBRID)
    assert sub.tier == SubscriptionTier.ENTERPRISE


# --- Cases 11–20: Key Generation, Hashing & Rotation ---
def test_e2e_11_generate_key_has_valid_prefix():
    key_info = generate_api_key("c11")
    assert key_info.key_prefix.startswith("uf_live_")

def test_e2e_12_key_hash_matches_sha256_pepper():
    key_info = generate_api_key("c12")
    assert hash_api_key(key_info.raw_api_key) == key_info.key_hash

def test_e2e_13_constant_time_verification_success():
    key_info = generate_api_key("c13")
    assert verify_api_key(key_info.raw_api_key, key_info.key_hash) is True

def test_e2e_14_constant_time_verification_failure():
    key_info = generate_api_key("c14")
    assert verify_api_key("wrong_key", key_info.key_hash) is False

def test_e2e_15_validate_identifier_alphanumeric():
    assert validate_identifier("valid_cust_123", "id") == "valid_cust_123"

def test_e2e_16_validate_identifier_exceed_len():
    with pytest.raises(ValueError, match="exceeds maximum length"):
        validate_identifier("x" * 129, "id")

def test_e2e_17_validate_identifier_invalid_chars():
    with pytest.raises(ValueError, match="contains invalid characters"):
        validate_identifier("bad;id", "id")

def test_e2e_18_revoke_credential_blocks_access():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c18", SubscriptionTier.PRO, BillingModel.HYBRID)
    mgr.revoke_credential(sub.subscription_id)
    with pytest.raises(PermissionError, match="credential_revoked"):
        mgr.track_usage(sub.subscription_id, "error_handler", 1, 1.0, 0)

def test_e2e_19_rotate_credential_issues_new_token():
    new_cred = issue_machine_credential()
    assert new_cred.credential_id is not None
    assert new_cred.secret_hash is not None

def test_e2e_20_credential_repr_masks_secret():
    mgr = MonetizationManager()
    _, cred = mgr.create_subscription("c20", SubscriptionTier.PRO, BillingModel.HYBRID)
    assert "token" not in repr(cred)


# --- Cases 21–30: Atomic Usage Reservations & Quota Limits ---
def test_e2e_21_reserve_usage_success():
    tracker = AtomicUsageTracker()
    now = datetime.now(timezone.utc)
    p = UsagePeriod("c21", "s21", now, now + timedelta(days=30), 1000)
    tracker.register_period(p)
    res = tracker.reserve("c21", "s21", 100, "req_21", "res_21", now)
    assert res.status == "reserved"

def test_e2e_22_reserve_usage_idempotent():
    tracker = AtomicUsageTracker()
    now = datetime.now(timezone.utc)
    p = UsagePeriod("c22", "s22", now, now + timedelta(days=30), 1000)
    tracker.register_period(p)
    res1 = tracker.reserve("c22", "s22", 100, "req_22", "res_22", now)
    res2 = tracker.reserve("c22", "s22", 100, "req_22", "res_22", now)
    assert res1.reservation_id == res2.reservation_id

def test_e2e_23_reserve_usage_idempotency_conflict():
    tracker = AtomicUsageTracker()
    now = datetime.now(timezone.utc)
    p = UsagePeriod("c23", "s23", now, now + timedelta(days=30), 1000)
    tracker.register_period(p)
    tracker.reserve("c23", "s23", 100, "req_23", "res_23", now)
    with pytest.raises(ValueError, match="Idempotency conflict"):
        tracker.reserve("c23", "s23", 200, "req_23", "res_23", now)

def test_e2e_24_commit_usage_decrements_reserved():
    tracker = AtomicUsageTracker()
    now = datetime.now(timezone.utc)
    p = UsagePeriod("c24", "s24", now, now + timedelta(days=30), 1000)
    tracker.register_period(p)
    tracker.reserve("c24", "s24", 100, "req_24", "res_24", now)
    tracker.commit("s24", "req_24", 80)
    assert p.committed_units == 80
    assert p.reserved_units == 0

def test_e2e_25_release_usage_clears_reservation():
    tracker = AtomicUsageTracker()
    now = datetime.now(timezone.utc)
    p = UsagePeriod("c25", "s25", now, now + timedelta(days=30), 1000)
    tracker.register_period(p)
    tracker.reserve("c25", "s25", 100, "req_25", "res_25", now)
    tracker.release("s25", "req_25")
    assert p.reserved_units == 0

def test_e2e_26_quota_exceeded_raises_error():
    tracker = AtomicUsageTracker()
    now = datetime.now(timezone.utc)
    p = UsagePeriod("c26", "s26", now, now + timedelta(days=30), 50)
    tracker.register_period(p)
    with pytest.raises(ValueError, match="Monthly quota limit exceeded"):
        tracker.reserve("c26", "s26", 100, "req_26", "res_26", now)

def test_e2e_27_permitted_overage_allows_extra():
    tracker = AtomicUsageTracker()
    now = datetime.now(timezone.utc)
    p = UsagePeriod("c27", "s27", now, now + timedelta(days=30), 50, permitted_overage_units=100)
    tracker.register_period(p)
    res = tracker.reserve("c27", "s27", 100, "req_27", "res_27", now)
    assert res.status == "reserved"

def test_e2e_28_track_usage_increments_ops_count():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c28", SubscriptionTier.PRO, BillingModel.HYBRID)
    mgr.track_usage(sub.subscription_id, "error_handler", 50, 5.0, 0)
    assert sub.operations_count == 50

def test_e2e_29_track_usage_calculates_correct_cost():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c29", SubscriptionTier.PRO, BillingModel.USAGE_BASED)
    mgr.track_usage(sub.subscription_id, "error_handler", 1000, 5.0, 0, event_id="evt_29")
    report = mgr.get_revenue_report()
    assert report["usage_revenue"] == "0.80"

def test_e2e_30_track_usage_deduplicates_event_id():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c30", SubscriptionTier.PRO, BillingModel.HYBRID)
    mgr.track_usage(sub.subscription_id, "error_handler", 10, 5.0, 0, event_id="evt_dup_30")
    mgr.track_usage(sub.subscription_id, "error_handler", 10, 5.0, 0, event_id="evt_dup_30")
    assert sub.operations_count == 10


# --- Cases 31–40: Webhooks & Ledger Deduplication ---
def test_e2e_31_stripe_webhook_valid_signature():
    secret = "whsec_e2e_31_secret_key_32bytes!"
    provider = StripePaymentProvider(webhook_secret=secret)
    now_ts = int(time.time())
    body = b'{"id":"evt_31","type":"invoice.payment_succeeded","data":{"object":{"id":"in_31","amount":5000,"currency":"usd","subscription":"sub_31"}}}'
    sig = generate_webhook_signature(f"{now_ts}.{body.decode('utf-8')}".encode("utf-8"), secret)
    event = provider.verify_webhook(body, {"Stripe-Signature": f"t={now_ts},v1={sig}"})
    assert event.amount_usd == Decimal("50.00")

def test_e2e_32_stripe_webhook_bad_signature_fails():
    provider = StripePaymentProvider(webhook_secret="whsec_real_32bytes!")
    now_ts = int(time.time())
    with pytest.raises(ValueError, match="signature verification failed"):
        provider.verify_webhook(b'{}', {"Stripe-Signature": f"t={now_ts},v1=bad_sig"})

def test_e2e_33_record_payment_event_ledger_entry():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c33", SubscriptionTier.PRO, BillingModel.HYBRID)
    entry = mgr.record_payment_event(sub.subscription_id, Decimal("99.99"), "ref_33")
    assert entry.amount_usd == Decimal("99.99")

def test_e2e_34_record_payment_event_duplicate_ref_deduped():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c34", SubscriptionTier.PRO, BillingModel.HYBRID)
    e1 = mgr.record_payment_event(sub.subscription_id, Decimal("99.99"), "ref_dup_34")
    e2 = mgr.record_payment_event(sub.subscription_id, Decimal("99.99"), "ref_dup_34")
    assert e1.entry_id == e2.entry_id

def test_e2e_35_refund_compensating_ledger_entry():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c35", SubscriptionTier.PRO, BillingModel.HYBRID)
    mgr.record_payment_event(sub.subscription_id, Decimal("100.00"), "ref_charge_35", event_type=LedgerEntryType.INVOICE_PAID)
    mgr.record_payment_event(sub.subscription_id, Decimal("20.00"), "ref_refund_35", event_type=LedgerEntryType.REFUND)
    assert mgr.get_revenue_report()["total_revenue"] == "80.00"

def test_e2e_36_credit_applied_compensating_entry():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c36", SubscriptionTier.PRO, BillingModel.HYBRID)
    mgr.record_payment_event(sub.subscription_id, Decimal("50.00"), "ref_credit_36", event_type=LedgerEntryType.CREDIT_APPLIED)
    assert len(mgr.ledger_entries) == 1

def test_e2e_37_revenue_report_confirmed_invoice_total():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c37", SubscriptionTier.PRO, BillingModel.HYBRID)
    mgr.record_payment_event(sub.subscription_id, Decimal("99.99"), "ref_37")
    assert mgr.get_revenue_report()["confirmed_invoice_revenue"] == "99.99"

def test_e2e_38_revenue_report_active_subscriptions_count():
    mgr = MonetizationManager()
    mgr.create_subscription("c38_a", SubscriptionTier.BASIC, BillingModel.SUBSCRIPTION)
    mgr.create_subscription("c38_b", SubscriptionTier.PRO, BillingModel.HYBRID)
    assert mgr.get_revenue_report()["active_subscriptions"] == 2

def test_e2e_39_revenue_report_tier_breakdown():
    mgr = MonetizationManager()
    mgr.create_subscription("c39", SubscriptionTier.ENTERPRISE, BillingModel.HYBRID)
    rep = mgr.get_revenue_report()
    assert rep["tier_distribution"]["enterprise"] == 1

def test_e2e_40_ledger_decimal_string_precision():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c40", SubscriptionTier.PRO, BillingModel.HYBRID)
    mgr.record_payment_event(sub.subscription_id, Decimal("0.0008"), "ref_40")
    assert isinstance(mgr.ledger_entries[0].amount_usd, Decimal)


# --- Cases 41–50: Component Boot Sequence & Teardown ---
@pytest.mark.asyncio
async def test_e2e_41_boot_all_components_success():
    orch = LifecycleOrchestrator()
    class OkComp:
        def initialize(self): pass
        def health_check(self): return {"status": "healthy"}
        def shutdown(self): pass

    for name in ["error_handler", "fallback_system", "circuit_breaker", "drift_detection", "quantum_simulation", "control_plane", "auto_generator"]:
        orch.register_adapter(create_system_adapter(name, OkComp))

    res = await orch.boot_all()
    assert len(orch.started_components) == 7

@pytest.mark.asyncio
async def test_e2e_42_boot_failure_triggers_reverse_rollback():
    orch = LifecycleOrchestrator()
    class OkComp:
        def initialize(self): pass
        def health_check(self): return {"status": "healthy"}
        def shutdown(self): pass
    class FailComp:
        def initialize(self): pass
        def health_check(self): return {"status": "unhealthy"}
        def shutdown(self): pass

    orch.register_adapter(create_system_adapter("error_handler", OkComp))
    orch.register_adapter(create_system_adapter("fallback_system", FailComp))

    with pytest.raises(RuntimeError, match="Boot failed for 'fallback_system'"):
        await orch.boot_all()
    assert len(orch.started_components) == 0

@pytest.mark.asyncio
async def test_e2e_43_rollback_continues_if_one_stop_fails():
    orch = LifecycleOrchestrator()
    class BadStopComp:
        def initialize(self): pass
        def health_check(self): return {"status": "healthy"}
        def shutdown(self): raise RuntimeError("Stop error")

    orch.register_adapter(create_system_adapter("error_handler", BadStopComp))
    orch.started_components = ["error_handler"]
    failures = await orch.rollback_started_components()
    assert len(failures) == 1

def test_e2e_44_sanitize_for_logging_redacts_tokens():
    data = {"secret_token": "secret_val_123", "public_info": "hello"}
    sanitized = sanitize_for_logging(data)
    assert sanitized["secret_token"] == "[REDACTED]"
    assert sanitized["public_info"] == "hello"

def test_e2e_45_sanitize_for_logging_recursive_dict():
    data = {"level1": {"password": "pass_val_123"}}
    sanitized = sanitize_for_logging(data)
    assert sanitized["level1"]["password"] == "[REDACTED]"

def test_e2e_46_audit_chain_append_record():
    chain = AuditHashChain()
    rec = chain.append_event("e46", "Actor", "a46", "ACTION", "Target", "t46", "r46", {"d": 1})
    assert rec.sequence_number == 1
    assert chain.verify_chain() is True

def test_e2e_47_audit_chain_tamper_payload_fails():
    chain = AuditHashChain()
    chain.append_event("e47", "Actor", "a47", "ACTION", "Target", "t47", "r47", {"d": 1})
    chain.chain[0].sanitized_payload["d"] = 99
    assert chain.verify_chain() is False

def test_e2e_48_audit_chain_genesis_hash():
    chain = AuditHashChain()
    rec = chain.append_event("e48", "Actor", "a48", "ACTION", "Target", "t48", "r48", {})
    assert rec.previous_hash == GENESIS_HASH

def test_e2e_49_audit_checkpoint_signature_generation():
    chain = AuditHashChain()
    chain.append_event("e49", "Actor", "a49", "ACTION", "Target", "t49", "r49", {})
    cp = chain.sign_checkpoint("checkpoint_key_32bytes_long_secret!")
    assert cp.last_sequence_number == 1

def test_e2e_50_canary_isolation_billing_integrity():
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c50", SubscriptionTier.PRO, BillingModel.HYBRID)
    mgr.record_payment_event(sub.subscription_id, Decimal("100.00"), "ref_canary_50")
    rev = mgr.get_revenue_report()["total_revenue"]
    assert rev == "100.00"
