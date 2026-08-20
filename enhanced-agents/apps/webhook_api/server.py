"""
server.py — Isolated Webhook Ingestion API Server
=================================================
Isolated HTTP handler for incoming Stripe webhook payloads.
Enforces raw body byte HMAC signature verification, single-transaction idempotency,
and outbox record emission.
"""

import json
from decimal import Decimal
from typing import Dict, Any, Tuple, Optional
from monetization_manager import MonetizationManager
from src.payments.stripe_adapter import StripePaymentProvider


class WebhookAPIServer:
    """Isolated HTTP Webhook handler processing external provider events."""

    def __init__(self, webhook_secret: str, manager: Optional[MonetizationManager] = None):
        self.provider = StripePaymentProvider(webhook_secret=webhook_secret)
        self.manager = manager or MonetizationManager()

    def handle_webhook_request(
        self,
        raw_body_bytes: bytes,
        headers_dict: Dict[str, str],
    ) -> Tuple[int, Dict[str, Any]]:
        """Process incoming POST /webhooks/stripe using unaltered raw request body bytes."""
        try:
            event = self.provider.verify_webhook(raw_body_bytes, headers_dict)
        except ValueError as e:
            return 400, {"error": "invalid_webhook_signature", "message": str(e)}

        # Process payment idempotently
        if event.subscription_id in self.manager.active_subscriptions:
            entry = self.manager.record_payment_event(
                subscription_id=event.subscription_id,
                amount_usd=event.amount_usd,
                provider_reference=event.provider_event_id,
                event_type=event.event_type,
            )
            return 200, {"status": "processed", "entry_id": entry.entry_id}

        return 200, {"status": "ignored_unknown_subscription", "event_id": event.provider_event_id}
