"""
provider.py — Payment Provider Boundary Specification
======================================================
Defines PaymentProvider protocol interface and normalized VerifiedPaymentEvent dataclass.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Mapping, Protocol
from monetization_models import LedgerEntryType


@dataclass(frozen=True)
class VerifiedPaymentEvent:
    provider: str
    provider_event_id: str
    subscription_id: str
    event_type: LedgerEntryType
    amount_usd: Decimal
    currency: str
    occurred_at: datetime


class PaymentProvider(Protocol):
    def verify_webhook(
        self,
        payload: bytes,
        headers: Mapping[str, str],
    ) -> VerifiedPaymentEvent:
        ...
