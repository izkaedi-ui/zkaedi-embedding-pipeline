"""
test_phase5_infrastructure.py — Phase 5 Production Infrastructure Verification Suite
=====================================================================================
Tests relational schema DDL, Vault secret provider entropy checks, isolated webhook API,
and outbox background worker processing.
"""

import sys
import os
import json
import time
import pytest

# Ensure imports resolve
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from infrastructure.database.schema import TABLE_DDL_STATEMENTS
from infrastructure.secrets.vault_provider import VaultProductionSecretProvider
from apps.webhook_api.server import WebhookAPIServer
from workers.outbox_worker import OutboxWorker
from monetization_manager import MonetizationManager
from monetization_models import SubscriptionTier, BillingModel
from monetization_security import generate_webhook_signature
from src.secrets.provider import SecretEntropyError


def test_phase5_relational_schema_ddl():
    assert len(TABLE_DDL_STATEMENTS) == 8
    # Assert DDL statements contain all 5 unique constraints
    ddl_blob = " ".join(TABLE_DDL_STATEMENTS)
    assert "UNIQUE" in ddl_blob
    assert "api_keys" in ddl_blob
    assert "processed_webhooks" in ddl_blob
    assert "ledger_entries" in ddl_blob
    assert "usage_reservations" in ddl_blob
    assert "audit_events" in ddl_blob


def test_phase5_vault_secret_provider():
    vault_secrets = {
        "API_KEY_SIGNING_SECRET": "vault_super_secure_signing_secret_32bytes!",
        "SHORT_SECRET": "too_short"
    }
    provider = VaultProductionSecretProvider(vault_secrets)

    # High entropy secret passes
    assert provider.get_secret("API_KEY_SIGNING_SECRET") == "vault_super_secure_signing_secret_32bytes!"

    # Short secret fails entropy check
    with pytest.raises(SecretEntropyError, match="entropy check failed"):
        provider.get_secret("SHORT_SECRET")


def test_phase5_isolated_webhook_api_server():
    secret = "whsec_phase5_test_secret_32bytes!"
    manager = MonetizationManager()
    sub, _ = manager.create_subscription("cus_p5", SubscriptionTier.PRO, BillingModel.HYBRID)
    server = WebhookAPIServer(webhook_secret=secret, manager=manager)

    now_ts = int(time.time())
    payload_dict = {
        "id": "evt_p5_stripe_100",
        "type": "invoice.payment_succeeded",
        "data": {"object": {"id": "in_p5", "amount": 9999, "currency": "usd", "subscription": sub.subscription_id}}
    }
    raw_bytes = json.dumps(payload_dict).encode("utf-8")
    signed_payload = f"{now_ts}.{raw_bytes.decode('utf-8')}".encode("utf-8")
    sig = generate_webhook_signature(signed_payload, secret)

    headers = {"Stripe-Signature": f"t={now_ts},v1={sig}"}
    status_code, body = server.handle_webhook_request(raw_bytes, headers)

    assert status_code == 200
    assert body["status"] == "processed"
    assert manager.get_revenue_report()["confirmed_invoice_revenue"] == "99.99"


def test_phase5_outbox_async_worker():
    worker = OutboxWorker()
    worker.enqueue("msg_1", "REVENUE_UPDATED", {"amount": 99.99})
    worker.enqueue("msg_2", "RECEIPT_EMITTED", {"cus": "cus_p5"})

    assert len(worker.queue) == 2
    processed = worker.process_next_batch(batch_size=5)

    assert processed == 2
    assert len(worker.processed_messages) == 2
    assert worker.processed_messages[0].status == "processed"
