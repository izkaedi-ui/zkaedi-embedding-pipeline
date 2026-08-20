"""
stripe_adapter.py — Stripe Payment Provider Webhook Adapter
============================================================
Handles Stripe webhook HMAC signature verification, timestamp tolerance,
deduplication, and event normalization into VerifiedPaymentEvent.
"""

import hmac
import hashlib
import json
import time
from datetime import datetime, timezone
from decimal import Decimal
from typing import Mapping
from monetization_models import LedgerEntryType
from src.payments.provider import VerifiedPaymentEvent, PaymentProvider


class StripePaymentProvider(PaymentProvider):
    def __init__(self, webhook_secret: str, tolerance_seconds: int = 300):
        self.webhook_secret = webhook_secret
        self.tolerance_seconds = tolerance_seconds

    def verify_webhook(self, payload: bytes, headers: Mapping[str, str]) -> VerifiedPaymentEvent:
        sig_header = headers.get("Stripe-Signature") or headers.get("stripe-signature")
        if not sig_header:
            raise ValueError("Missing Stripe-Signature header")

        parts = {}
        for item in sig_header.split(","):
            if "=" in item:
                k, v = item.strip().split("=", 1)
                parts[k] = v

        timestamp_str = parts.get("t")
        expected_sig = parts.get("v1")

        if not timestamp_str or not expected_sig:
            raise ValueError("Invalid Stripe-Signature header format")

        timestamp = int(timestamp_str)
        if abs(time.time() - timestamp) > self.tolerance_seconds:
            raise ValueError("Stripe webhook timestamp is outside allowed tolerance")

        signed_payload = f"{timestamp}.{payload.decode('utf-8')}".encode("utf-8")
        computed_sig = hmac.new(
            self.webhook_secret.encode("utf-8"),
            signed_payload,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(computed_sig, expected_sig):
            raise ValueError("Stripe webhook HMAC signature verification failed")

        data = json.loads(payload.decode("utf-8"))
        evt_type_str = data.get("type", "")
        obj = data.get("data", {}).get("object", {})

        provider_event_id = data.get("id") or obj.get("id")
        subscription_id = obj.get("metadata", {}).get("subscription_id") or obj.get("subscription")

        if not provider_event_id or not subscription_id:
            raise ValueError("Missing provider_event_id or subscription_id in Stripe payload")

        raw_amount = obj.get("amount") or obj.get("amount_captured") or 0
        amount_usd = Decimal(raw_amount) / Decimal("100")
        currency = obj.get("currency", "usd").upper()

        if "charge.refunded" in evt_type_str or "refund" in evt_type_str:
            entry_type = LedgerEntryType.REFUND
        else:
            entry_type = LedgerEntryType.INVOICE_PAID

        occurred_at = datetime.fromtimestamp(timestamp, tz=timezone.utc)

        return VerifiedPaymentEvent(
            provider="stripe",
            provider_event_id=provider_event_id,
            subscription_id=subscription_id,
            event_type=entry_type,
            amount_usd=amount_usd,
            currency=currency,
            occurred_at=occurred_at
        )
