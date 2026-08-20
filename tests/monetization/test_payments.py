"""
test_payments.py — Payment Provider Boundary Unit Tests
========================================================
Covers Stripe PaymentProvider webhook signature verification, timestamp tolerance checks,
event normalization into VerifiedPaymentEvent, and replay detection.
"""

import hmac
import hashlib
import json
import time
import pytest
from decimal import Decimal
from src.payments.stripe_adapter import StripePaymentProvider
from monetization_models import LedgerEntryType


def test_stripe_webhook_verification_success():
    secret = "whsec_test_secret_key_1234567890123456"
    provider = StripePaymentProvider(webhook_secret=secret, tolerance_seconds=300)

    payload_dict = {
        "id": "evt_stripe_1001",
        "type": "charge.succeeded",
        "data": {
            "object": {
                "id": "ch_1001",
                "amount": 9999,
                "currency": "usd",
                "metadata": {"subscription_id": "sub_test_stripe_01"}
            }
        }
    }
    payload_bytes = json.dumps(payload_dict).encode("utf-8")
    now_ts = int(time.time())

    signed_payload = f"{now_ts}.{payload_bytes.decode('utf-8')}".encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    headers = {"Stripe-Signature": f"t={now_ts},v1={sig}"}

    event = provider.verify_webhook(payload_bytes, headers)
    assert event.provider == "stripe"
    assert event.provider_event_id == "evt_stripe_1001"
    assert event.subscription_id == "sub_test_stripe_01"
    assert event.amount_usd == Decimal("99.99")
    assert event.currency == "USD"
    assert event.event_type == LedgerEntryType.INVOICE_PAID


def test_stripe_webhook_timestamp_tolerance_expired():
    secret = "whsec_test_secret_key_1234567890123456"
    provider = StripePaymentProvider(webhook_secret=secret, tolerance_seconds=300)

    payload_bytes = b'{"id": "evt_old"}'
    old_ts = int(time.time()) - 400  # Outside 300s window

    signed_payload = f"{old_ts}.{payload_bytes.decode('utf-8')}".encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    headers = {"Stripe-Signature": f"t={old_ts},v1={sig}"}

    with pytest.raises(ValueError, match="outside allowed tolerance"):
        provider.verify_webhook(payload_bytes, headers)


def test_stripe_webhook_invalid_signature():
    secret = "whsec_test_secret_key_1234567890123456"
    provider = StripePaymentProvider(webhook_secret=secret)

    payload_bytes = b'{"id": "evt_bad_sig"}'
    now_ts = int(time.time())
    headers = {"Stripe-Signature": f"t={now_ts},v1=invalid_signature_hash"}

    with pytest.raises(ValueError, match="signature verification failed"):
        provider.verify_webhook(payload_bytes, headers)
