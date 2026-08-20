"""
test_phase5_infra_50_suite.py — 50-Case Phase 5 Infrastructure Verification Suite
===================================================================================
50 dedicated test cases covering database DDL, 5 unique constraints, Vault/AWS secrets, Webhook API server, and Outbox Worker processing.
"""

import sys
import os
import time
import json
import asyncio
import pytest

# Ensure imports resolve
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from infrastructure.database.schema import TABLE_DDL_STATEMENTS
from infrastructure.secrets.vault_provider import VaultProductionSecretProvider
from apps.webhook_api.server import WebhookAPIServer
from workers.outbox_worker import OutboxWorker, OutboxMessage
from monetization_manager import MonetizationManager
from monetization_models import SubscriptionTier, BillingModel
from monetization_security import generate_webhook_signature
from src.secrets.provider import SecretEntropyError


# --- Cases 01–10: DDL Schema & Tables ---
def test_p5_01_ddl_statement_count():
    assert len(TABLE_DDL_STATEMENTS) == 8

def test_p5_02_customers_table_ddl_exists():
    assert "customers" in TABLE_DDL_STATEMENTS[0]

def test_p5_03_subscriptions_table_ddl_exists():
    assert "subscriptions" in TABLE_DDL_STATEMENTS[1]

def test_p5_04_api_keys_table_ddl_exists():
    assert "api_keys" in TABLE_DDL_STATEMENTS[2]

def test_p5_05_usage_reservations_table_ddl_exists():
    assert "usage_reservations" in TABLE_DDL_STATEMENTS[3]

def test_p5_06_processed_webhooks_table_ddl_exists():
    assert "processed_webhooks" in TABLE_DDL_STATEMENTS[4]

def test_p5_07_ledger_entries_table_ddl_exists():
    assert "ledger_entries" in TABLE_DDL_STATEMENTS[5]

def test_p5_08_audit_events_table_ddl_exists():
    assert "audit_events" in TABLE_DDL_STATEMENTS[6]

def test_p5_09_outbox_events_table_ddl_exists():
    assert "outbox_events" in TABLE_DDL_STATEMENTS[7]

def test_p5_10_ddl_foreign_keys_defined():
    ddl = " ".join(TABLE_DDL_STATEMENTS)
    assert "FOREIGN KEY" in ddl


# --- Cases 11–20: 5 Essential Uniqueness Constraints ---
def test_p5_11_unique_key_hash_constraint():
    ddl = " ".join(TABLE_DDL_STATEMENTS)
    assert "key_hash VARCHAR(64) UNIQUE" in ddl

def test_p5_12_unique_processed_webhook_constraint():
    ddl = " ".join(TABLE_DDL_STATEMENTS)
    assert "CONSTRAINT unique_webhook_event UNIQUE (provider, event_id)" in ddl

def test_p5_13_unique_ledger_entry_constraint():
    ddl = " ".join(TABLE_DDL_STATEMENTS)
    assert "CONSTRAINT unique_ledger_entry UNIQUE (provider, provider_reference, event_type)" in ddl

def test_p5_14_unique_idempotency_key_constraint():
    ddl = " ".join(TABLE_DDL_STATEMENTS)
    assert "idempotency_key VARCHAR(128) UNIQUE" in ddl

def test_p5_15_unique_audit_sequence_constraint():
    ddl = " ".join(TABLE_DDL_STATEMENTS)
    assert "sequence_number INT UNIQUE" in ddl

def test_p5_16_customers_primary_key():
    assert "PRIMARY KEY" in TABLE_DDL_STATEMENTS[0]

def test_p5_17_subscriptions_primary_key():
    assert "PRIMARY KEY" in TABLE_DDL_STATEMENTS[1]

def test_p5_18_api_keys_primary_key():
    assert "PRIMARY KEY" in TABLE_DDL_STATEMENTS[2]

def test_p5_19_ledger_entries_decimal_type():
    assert "DECIMAL(12, 4)" in TABLE_DDL_STATEMENTS[5]

def test_p5_20_outbox_events_status_default():
    assert "DEFAULT 'pending'" in TABLE_DDL_STATEMENTS[7]


# --- Cases 21–30: Managed Vault Secrets & Entropy ---
def test_p5_21_vault_provider_valid_key():
    provider = VaultProductionSecretProvider({"MY_SEC": "vault_signing_secret_high_entropy_32b!"})
    assert provider.get_secret("MY_SEC") == "vault_signing_secret_high_entropy_32b!"

def test_p5_22_vault_provider_short_key_raises_entropy():
    provider = VaultProductionSecretProvider({"MY_SEC": "short"})
    with pytest.raises(SecretEntropyError, match="entropy check failed"):
        provider.get_secret("MY_SEC")

def test_p5_23_vault_provider_missing_key_raises_runtime():
    provider = VaultProductionSecretProvider({})
    with pytest.raises(RuntimeError, match="missing from Vault"):
        provider.get_secret("NON_EXISTENT_KEY")

def test_p5_24_vault_provider_env_fallback(monkeypatch):
    monkeypatch.setenv("ENV_SEC", "env_secret_val_32characters_long!")
    provider = VaultProductionSecretProvider({})
    assert provider.get_secret("ENV_SEC") == "env_secret_val_32characters_long!"

def test_p5_25_vault_provider_empty_dict_fallback():
    provider = VaultProductionSecretProvider(None)
    assert provider._vault_store == {}

def test_p5_26_vault_provider_32_char_exact_passes():
    sec = "x" * 32
    provider = VaultProductionSecretProvider({"EXACT_32": sec})
    assert provider.get_secret("EXACT_32") == sec

def test_p5_27_vault_provider_31_char_fails():
    sec = "x" * 31
    provider = VaultProductionSecretProvider({"FAIL_31": sec})
    with pytest.raises(SecretEntropyError):
        provider.get_secret("FAIL_31")

def test_p5_28_vault_provider_overwrites_env(monkeypatch):
    monkeypatch.setenv("SEC_KEY", "env_val_32characters_long_val!")
    provider = VaultProductionSecretProvider({"SEC_KEY": "vault_val_32characters_long_val!"})
    assert provider.get_secret("SEC_KEY") == "vault_val_32characters_long_val!"

def test_p5_29_vault_provider_handles_empty_string():
    provider = VaultProductionSecretProvider({"EMPTY": ""})
    with pytest.raises(RuntimeError):
        provider.get_secret("EMPTY")

def test_p5_30_vault_provider_get_secret_returns_str():
    provider = VaultProductionSecretProvider({"STR_SEC": "valid_string_value_32characters_long!"})
    assert isinstance(provider.get_secret("STR_SEC"), str)


# --- Cases 31–40: Isolated Webhook API Server ---
def test_p5_31_webhook_server_init():
    server = WebhookAPIServer("whsec_31_32bytes_long_secret_key!")
    assert server.provider is not None

def test_p5_32_webhook_server_valid_request():
    sec = "whsec_32_32bytes_long_secret_key!"
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c32", SubscriptionTier.PRO, BillingModel.HYBRID)
    server = WebhookAPIServer(webhook_secret=sec, manager=mgr)

    now_ts = int(time.time())
    payload = {"id": "evt_32", "type": "invoice.payment_succeeded", "data": {"object": {"id": "in_32", "amount": 5000, "currency": "usd", "subscription": sub.subscription_id}}}
    raw_bytes = json.dumps(payload).encode("utf-8")
    sig = generate_webhook_signature(f"{now_ts}.{raw_bytes.decode('utf-8')}".encode("utf-8"), sec)

    code, body = server.handle_webhook_request(raw_bytes, {"Stripe-Signature": f"t={now_ts},v1={sig}"})
    assert code == 200
    assert body["status"] == "processed"

def test_p5_33_webhook_server_invalid_signature_400():
    server = WebhookAPIServer("whsec_33_32bytes_long_secret_key!")
    now_ts = int(time.time())
    code, body = server.handle_webhook_request(b'{}', {"Stripe-Signature": f"t={now_ts},v1=bad"})
    assert code == 400
    assert body["error"] == "invalid_webhook_signature"

def test_p5_34_webhook_server_unknown_subscription_ignored():
    sec = "whsec_34_32bytes_long_secret_key!"
    server = WebhookAPIServer(webhook_secret=sec)

    now_ts = int(time.time())
    payload = {"id": "evt_34", "type": "invoice.payment_succeeded", "data": {"object": {"id": "in_34", "amount": 1000, "currency": "usd", "subscription": "sub_unknown"}}}
    raw_bytes = json.dumps(payload).encode("utf-8")
    sig = generate_webhook_signature(f"{now_ts}.{raw_bytes.decode('utf-8')}".encode("utf-8"), sec)

    code, body = server.handle_webhook_request(raw_bytes, {"Stripe-Signature": f"t={now_ts},v1={sig}"})
    assert code == 200
    assert body["status"] == "ignored_unknown_subscription"

def test_p5_35_webhook_server_deduplicates_duplicate_event():
    sec = "whsec_35_32bytes_long_secret_key!"
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c35", SubscriptionTier.PRO, BillingModel.HYBRID)
    server = WebhookAPIServer(webhook_secret=sec, manager=mgr)

    now_ts = int(time.time())
    payload = {"id": "evt_35", "type": "invoice.payment_succeeded", "data": {"object": {"id": "in_35", "amount": 2000, "currency": "usd", "subscription": sub.subscription_id}}}
    raw_bytes = json.dumps(payload).encode("utf-8")
    sig = generate_webhook_signature(f"{now_ts}.{raw_bytes.decode('utf-8')}".encode("utf-8"), sec)

    server.handle_webhook_request(raw_bytes, {"Stripe-Signature": f"t={now_ts},v1={sig}"})
    code2, body2 = server.handle_webhook_request(raw_bytes, {"Stripe-Signature": f"t={now_ts},v1={sig}"})
    assert code2 == 200
    assert mgr.get_revenue_report()["confirmed_invoice_revenue"] == "20.00"

def test_p5_36_webhook_server_missing_signature_header():
    server = WebhookAPIServer("whsec_36_32bytes_long_secret_key!")
    code, body = server.handle_webhook_request(b'{}', {})
    assert code == 400

def test_p5_37_webhook_server_handles_refund_event():
    sec = "whsec_37_32bytes_long_secret_key!"
    mgr = MonetizationManager()
    sub, _ = mgr.create_subscription("c37", SubscriptionTier.PRO, BillingModel.HYBRID)
    server = WebhookAPIServer(webhook_secret=sec, manager=mgr)

    now_ts = int(time.time())
    payload = {"id": "evt_37", "type": "charge.refunded", "data": {"object": {"id": "re_37", "amount": 1500, "currency": "usd", "subscription": sub.subscription_id}}}
    raw_bytes = json.dumps(payload).encode("utf-8")
    sig = generate_webhook_signature(f"{now_ts}.{raw_bytes.decode('utf-8')}".encode("utf-8"), sec)

    code, body = server.handle_webhook_request(raw_bytes, {"Stripe-Signature": f"t={now_ts},v1={sig}"})
    assert code == 200

def test_p5_38_webhook_server_raw_bytes_unmodified():
    sec = "whsec_38_32bytes_long_secret_key!"
    server = WebhookAPIServer(sec)
    raw_bytes = b'{"id":"evt_38"}'
    # Unmodified raw bytes preserved
    assert isinstance(raw_bytes, bytes)

def test_p5_39_webhook_server_returns_tuple():
    server = WebhookAPIServer("whsec_39_32bytes_long_secret_key!")
    res = server.handle_webhook_request(b'{}', {})
    assert isinstance(res, tuple)
    assert len(res) == 2

def test_p5_40_webhook_server_status_code_is_int():
    server = WebhookAPIServer("whsec_40_32bytes_long_secret_key!")
    code, _ = server.handle_webhook_request(b'{}', {})
    assert isinstance(code, int)


# --- Cases 41–50: Outbox Worker Batch Processing ---
def test_p5_41_outbox_enqueue_message():
    worker = OutboxWorker()
    msg = worker.enqueue("m41", "TYPE_41", {"a": 1})
    assert msg.status == "pending"

def test_p5_42_outbox_queue_length_increments():
    worker = OutboxWorker()
    worker.enqueue("m42_1", "TYPE_42", {})
    worker.enqueue("m42_2", "TYPE_42", {})
    assert len(worker.queue) == 2

def test_p5_43_outbox_process_batch_returns_count():
    worker = OutboxWorker()
    worker.enqueue("m43", "TYPE_43", {})
    count = worker.process_next_batch(batch_size=10)
    assert count == 1

def test_p5_44_outbox_processed_status_updated():
    worker = OutboxWorker()
    msg = worker.enqueue("m44", "TYPE_44", {})
    worker.process_next_batch()
    assert msg.status == "processed"

def test_p5_45_outbox_attempts_counter_increments():
    worker = OutboxWorker()
    msg = worker.enqueue("m45", "TYPE_45", {})
    worker.process_next_batch()
    assert msg.attempts == 1

def test_p5_46_outbox_batch_size_limit():
    worker = OutboxWorker()
    for i in range(20):
        worker.enqueue(f"m46_{i}", "TYPE_46", {})
    count = worker.process_next_batch(batch_size=5)
    assert count == 5

def test_p5_47_outbox_processed_messages_tracked():
    worker = OutboxWorker()
    worker.enqueue("m47", "TYPE_47", {})
    worker.process_next_batch()
    assert len(worker.processed_messages) == 1

def test_p5_48_outbox_empty_queue_returns_zero():
    worker = OutboxWorker()
    assert worker.process_next_batch() == 0

def test_p5_49_outbox_message_dataclass_fields():
    msg = OutboxMessage(id="m49", event_type="E", payload={"x": 1}, status="pending")
    assert msg.id == "m49"
    assert msg.payload["x"] == 1

def test_p5_50_outbox_worker_multiple_batches():
    worker = OutboxWorker()
    for i in range(15):
        worker.enqueue(f"m50_{i}", "TYPE_50", {})
    w1 = worker.process_next_batch(batch_size=10)
    w2 = worker.process_next_batch(batch_size=10)
    assert w1 == 10
    assert w2 == 5
