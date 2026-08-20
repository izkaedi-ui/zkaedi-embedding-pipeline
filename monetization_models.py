from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Set, Optional, Any

MAX_PROVIDER_REFERENCE_LENGTH = 128


class SubscriptionTier(str, Enum):
    BASIC = "basic"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class BillingModel(str, Enum):
    SUBSCRIPTION = "subscription"
    USAGE_BASED = "usage_based"
    HYBRID = "hybrid"


class SubscriptionStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"
    DELINQUENT = "delinquent"


class LedgerEntryType(str, Enum):
    INVOICE_PAID = "invoice_paid"
    USAGE_CHARGE = "usage_charge"
    REFUND = "refund"
    CREDIT_APPLIED = "credit_applied"


EXTERNAL_PAYMENT_EVENTS = {
    LedgerEntryType.INVOICE_PAID,
    LedgerEntryType.REFUND,
    LedgerEntryType.CREDIT_APPLIED,
}

INTERNAL_LEDGER_EVENTS = {
    LedgerEntryType.USAGE_CHARGE,
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class PricingTier:
    name: str
    monthly_price: Decimal
    annual_price: Decimal
    operation_rate: Decimal
    features: List[str]
    limits: Dict[str, int]
    cascade_access: Set[str]


@dataclass(frozen=True)
class IssuedCredential:
    credential_id: str
    raw_secret: str
    secret_hash: str
    prefix: str

    def __repr__(self) -> str:
        return f"IssuedCredential(id='{self.credential_id}', prefix='{self.prefix}', hash='{self.secret_hash[:8]}...')"


@dataclass
class Subscription:
    subscription_id: str
    user_id: str
    tier: SubscriptionTier
    billing_model: BillingModel
    status: SubscriptionStatus
    created_at: datetime
    billing_period_start: datetime
    billing_period_end: datetime
    credential_id: str
    secret_hash: str
    prefix: str
    is_revoked: bool = False
    revoked_at: Optional[datetime] = None
    operations_count: int = 0
    memory_usage_mb: float = 0.0
    error_count: int = 0
    cascade_usage: Dict[str, int] = field(default_factory=dict)

    def __repr__(self) -> str:
        return (
            f"Subscription(id='{self.subscription_id}', user='{self.user_id}', "
            f"tier='{self.tier.value}', status='{self.status.value}', prefix='{self.prefix}')"
        )

    def to_json_dict(self) -> Dict[str, Any]:
        return {
            "subscription_id": self.subscription_id,
            "user_id": self.user_id,
            "tier": self.tier.value,
            "billing_model": self.billing_model.value,
            "status": self.status.value,
            "is_revoked": self.is_revoked,
            "revoked_at": self.revoked_at.isoformat() if self.revoked_at else None,
            "created_at": self.created_at.isoformat(),
            "billing_period_start": self.billing_period_start.isoformat(),
            "billing_period_end": self.billing_period_end.isoformat(),
            "credential_prefix": self.prefix,
            "usage": {
                "operations_count": self.operations_count,
                "memory_usage_mb": self.memory_usage_mb,
                "error_count": self.error_count,
                "cascade_usage": dict(self.cascade_usage),
            },
        }


@dataclass(frozen=True)
class UsageEvent:
    event_id: str
    subscription_id: str
    cascade_system: str
    operations: int
    memory_usage_mb: float
    errors: int
    charge_usd: Decimal
    occurred_at: datetime


@dataclass(frozen=True)
class LedgerEntry:
    entry_id: str
    subscription_id: str
    tier: SubscriptionTier
    amount_usd: Decimal
    currency: str
    entry_type: LedgerEntryType
    provider_reference: str
    occurred_at: datetime

    def to_json_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "subscription_id": self.subscription_id,
            "tier": self.tier.value,
            "amount_usd": str(self.amount_usd),
            "currency": self.currency,
            "entry_type": self.entry_type.value,
            "provider_reference": self.provider_reference,
            "occurred_at": self.occurred_at.isoformat(),
        }
