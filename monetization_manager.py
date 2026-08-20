from __future__ import annotations

import math
import uuid
import threading
from decimal import Decimal
from datetime import timedelta
from typing import Any, Dict, List, Optional, Set, Tuple

from monetization_models import (
    SubscriptionTier,
    BillingModel,
    SubscriptionStatus,
    LedgerEntryType,
    EXTERNAL_PAYMENT_EVENTS,
    INTERNAL_LEDGER_EVENTS,
    MAX_PROVIDER_REFERENCE_LENGTH,
    PricingTier,
    Subscription,
    UsageEvent,
    LedgerEntry,
    IssuedCredential,
    utc_now,
)
from monetization_security import issue_machine_credential


class MonetizationManager:
    """In-Memory Billing & Entitlement Engine (Hardened Prototype Model).
    Note: Production deployment requires replacing in-memory dictionary storage
    with ACID database persistence (e.g. PostgreSQL/SQLite + Redis lock).
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.pricing_tiers: Dict[SubscriptionTier, PricingTier] = {
            SubscriptionTier.BASIC: PricingTier(
                name="Basic",
                monthly_price=Decimal("29.99"),
                annual_price=Decimal("299.99"),
                operation_rate=Decimal("0.0010"),
                features=["Basic Error Handling", "Simple Fallbacks", "Basic Monitoring"],
                limits={"operations_per_month": 10000, "cascade_systems": 2},
                cascade_access=frozenset({"error_handler", "fallback_system"}),
            ),
            SubscriptionTier.PRO: PricingTier(
                name="Pro",
                monthly_price=Decimal("99.99"),
                annual_price=Decimal("999.99"),
                operation_rate=Decimal("0.0008"),
                features=["Advanced Error Handling", "Circuit Breakers", "Drift Detection", "Quantum Simulation"],
                limits={"operations_per_month": 100000, "cascade_systems": 5},
                cascade_access=frozenset({
                    "error_handler",
                    "fallback_system",
                    "circuit_breaker",
                    "drift_detection",
                    "quantum_simulation",
                }),
            ),
            SubscriptionTier.ENTERPRISE: PricingTier(
                name="Enterprise",
                monthly_price=Decimal("299.99"),
                annual_price=Decimal("2999.99"),
                operation_rate=Decimal("0.0006"),
                features=["All Cascade Systems", "Control Plane", "Auto Generator", "Custom Configurations"],
                limits={"operations_per_month": 1000000, "cascade_systems": 7},
                cascade_access=frozenset({
                    "error_handler",
                    "fallback_system",
                    "circuit_breaker",
                    "drift_detection",
                    "quantum_simulation",
                    "control_plane",
                    "auto_generator",
                }),
            ),
        }
        self.active_subscriptions: Dict[str, Subscription] = {}
        self.ledger_entries: List[LedgerEntry] = []
        self.payment_events_by_reference: Dict[str, LedgerEntry] = {}
        self.usage_events_by_key: Dict[Tuple[str, str], UsageEvent] = {}

    def create_subscription(
        self,
        user_id: str,
        tier: SubscriptionTier,
        billing_model: BillingModel,
    ) -> Tuple[Subscription, IssuedCredential]:
        subscription_id = str(uuid.uuid4())
        credential = issue_machine_credential()
        now = utc_now()
        period_end = now + timedelta(days=30)

        subscription = Subscription(
            subscription_id=subscription_id,
            user_id=user_id,
            tier=tier,
            billing_model=billing_model,
            status=SubscriptionStatus.ACTIVE,
            created_at=now,
            billing_period_start=now,
            billing_period_end=period_end,
            credential_id=credential.credential_id,
            secret_hash=credential.secret_hash,
            prefix=credential.prefix,
        )

        with self._lock:
            self.active_subscriptions[subscription_id] = subscription

        return subscription, credential

    def record_payment_event(
        self,
        subscription_id: str,
        amount_usd: Decimal,
        provider_reference: str,
        event_type: LedgerEntryType = LedgerEntryType.INVOICE_PAID,
        currency: str = "USD",
    ) -> LedgerEntry:
        """Record confirmed payment or adjustment event with strict type checks, length bounds, and conflict detection."""
        # 1. Type and Value Validations
        if not isinstance(amount_usd, Decimal):
            raise TypeError(f"amount_usd must be a Decimal instance, got '{type(amount_usd).__name__}'")

        if not amount_usd.is_finite() or amount_usd <= Decimal("0"):
            raise ValueError(f"amount_usd must be finite and positive Decimal, got '{amount_usd}'")

        if not provider_reference or not str(provider_reference).strip():
            raise ValueError("provider_reference is required and cannot be empty")

        clean_ref = str(provider_reference).strip()
        if len(clean_ref) > MAX_PROVIDER_REFERENCE_LENGTH:
            raise ValueError(f"provider_reference exceeds maximum allowed length of {MAX_PROVIDER_REFERENCE_LENGTH} characters")

        if currency != "USD":
            raise ValueError(f"only USD currency is supported in Phase 1, got '{currency}'")

        if not isinstance(event_type, LedgerEntryType):
            if isinstance(event_type, str):
                try:
                    event_type = LedgerEntryType(event_type)
                except ValueError:
                    raise ValueError(f"unsupported payment event type '{event_type}'")
            else:
                raise ValueError(f"unsupported payment event type '{event_type}'")

        if event_type not in EXTERNAL_PAYMENT_EVENTS:
            raise ValueError(f"event_type '{event_type.value}' is an internal event type and cannot be recorded via external payment interface")

        # 2. Atomic Idempotency Lookup & Conflicting Replay Check
        with self._lock:
            existing = self.payment_events_by_reference.get(clean_ref)
            if existing is not None:
                if (
                    existing.subscription_id != subscription_id
                    or existing.amount_usd != amount_usd
                    or existing.entry_type != event_type
                    or existing.currency != currency
                ):
                    raise ValueError(f"Idempotency conflict: provider_reference '{clean_ref}' reused with conflicting event payload!")
                return existing

            subscription = self.active_subscriptions.get(subscription_id)
            if not subscription:
                raise KeyError(f"Cannot record payment event for non-existent subscription '{subscription_id}'")

            entry = LedgerEntry(
                entry_id=str(uuid.uuid4()),
                subscription_id=subscription_id,
                tier=subscription.tier,
                amount_usd=amount_usd,
                currency=currency,
                entry_type=event_type,
                provider_reference=clean_ref,
                occurred_at=utc_now(),
            )
            self.ledger_entries.append(entry)
            self.payment_events_by_reference[clean_ref] = entry
            return entry

    def revoke_credential(self, subscription_id: str) -> bool:
        with self._lock:
            subscription = self.active_subscriptions.get(subscription_id)
            if not subscription:
                return False
            subscription.is_revoked = True
            subscription.revoked_at = utc_now()
            subscription.status = SubscriptionStatus.SUSPENDED
            return True

    def _validate_authorization_locked(
        self,
        subscription: Optional[Subscription],
        cascade_system: str,
        requested_operations: int,
    ) -> None:
        if not subscription:
            raise PermissionError("subscription_not_found")

        if subscription.is_revoked:
            raise PermissionError("credential_revoked")

        if subscription.status != SubscriptionStatus.ACTIVE:
            raise PermissionError(f"subscription_inactive_status_{subscription.status.value}")

        now = utc_now()
        if now > subscription.billing_period_end:
            raise PermissionError("billing_period_expired")

        pricing = self.pricing_tiers[subscription.tier]
        if cascade_system not in pricing.cascade_access:
            raise PermissionError(f"unauthorized_system_{cascade_system}_for_tier_{subscription.tier.value}")

        max_ops = pricing.limits.get("operations_per_month", 0)
        if subscription.operations_count + requested_operations > max_ops:
            raise PermissionError(f"monthly_limit_exceeded_limit_{max_ops}_current_{subscription.operations_count}")

    def track_usage(
        self,
        subscription_id: str,
        cascade_system: str,
        operations: int,
        memory_usage_mb: float,
        errors: int,
        event_id: Optional[str] = None,
    ) -> bool:
        if operations <= 0:
            raise ValueError(f"operations must be greater than zero, got {operations}")
        if errors < 0:
            raise ValueError(f"errors cannot be negative, got {errors}")
        if not math.isfinite(memory_usage_mb) or memory_usage_mb < 0:
            raise ValueError(f"memory_usage_mb must be a finite non-negative number, got {memory_usage_mb}")

        evt_str = event_id or str(uuid.uuid4())
        scoped_evt_key = (subscription_id, evt_str)

        with self._lock:
            # Idempotent lookup & payload conflict check
            existing_usage = self.usage_events_by_key.get(scoped_evt_key)
            if existing_usage is not None:
                if (
                    existing_usage.cascade_system != cascade_system
                    or existing_usage.operations != operations
                    or existing_usage.memory_usage_mb != memory_usage_mb
                    or existing_usage.errors != errors
                ):
                    raise ValueError(f"Idempotency conflict: event_id '{evt_str}' reused with conflicting usage payload!")
                return True

            subscription = self.active_subscriptions.get(subscription_id)
            self._validate_authorization_locked(subscription, cascade_system, operations)
            assert subscription is not None

            pricing = self.pricing_tiers[subscription.tier]

            subscription.operations_count += operations
            subscription.memory_usage_mb = max(subscription.memory_usage_mb, memory_usage_mb)
            subscription.error_count += errors
            subscription.cascade_usage[cascade_system] = (
                subscription.cascade_usage.get(cascade_system, 0) + operations
            )

            charge_usd = Decimal("0.00")
            if subscription.billing_model in (BillingModel.USAGE_BASED, BillingModel.HYBRID):
                charge_usd = (Decimal(operations) * pricing.operation_rate).quantize(Decimal("0.0001"))
                if charge_usd > Decimal("0"):
                    entry = LedgerEntry(
                        entry_id=str(uuid.uuid4()),
                        subscription_id=subscription_id,
                        tier=subscription.tier,
                        amount_usd=charge_usd,
                        currency="USD",
                        entry_type=LedgerEntryType.USAGE_CHARGE,
                        provider_reference=evt_str,
                        occurred_at=utc_now(),
                    )
                    self.ledger_entries.append(entry)

            usage_record = UsageEvent(
                event_id=evt_str,
                subscription_id=subscription_id,
                cascade_system=cascade_system,
                operations=operations,
                memory_usage_mb=memory_usage_mb,
                errors=errors,
                charge_usd=charge_usd,
                occurred_at=utc_now(),
            )
            self.usage_events_by_key[scoped_evt_key] = usage_record

        return True

    def calculate_usage_revenue(self, operations: int, tier: SubscriptionTier) -> Decimal:
        if operations <= 0:
            return Decimal("0.00")
        pricing = self.pricing_tiers[tier]
        return (Decimal(operations) * pricing.operation_rate).quantize(Decimal("0.01"))

    def get_revenue_report(self) -> Dict[str, Any]:
        total_revenue = Decimal("0.00")
        confirmed_invoice_revenue = Decimal("0.00")
        usage_revenue = Decimal("0.00")
        revenue_by_tier: Dict[str, Decimal] = {}

        with self._lock:
            active_count = len([s for s in self.active_subscriptions.values() if s.status == SubscriptionStatus.ACTIVE and not s.is_revoked])
            sub_count = len(self.active_subscriptions)

            for entry in self.ledger_entries:
                tier_str = entry.tier.value
                if entry.entry_type == LedgerEntryType.INVOICE_PAID:
                    confirmed_invoice_revenue += entry.amount_usd
                    total_revenue += entry.amount_usd
                    revenue_by_tier[tier_str] = revenue_by_tier.get(tier_str, Decimal("0")) + entry.amount_usd
                elif entry.entry_type == LedgerEntryType.USAGE_CHARGE:
                    usage_revenue += entry.amount_usd
                    total_revenue += entry.amount_usd
                    revenue_by_tier[tier_str] = revenue_by_tier.get(tier_str, Decimal("0")) + entry.amount_usd
                elif entry.entry_type in (LedgerEntryType.REFUND, LedgerEntryType.CREDIT_APPLIED):
                    total_revenue -= entry.amount_usd
                    revenue_by_tier[tier_str] = revenue_by_tier.get(tier_str, Decimal("0")) - entry.amount_usd

            tier_dist = self._get_tier_distribution_locked()

        return {
            "total_revenue": str(total_revenue.quantize(Decimal("0.01"))),
            "confirmed_invoice_revenue": str(confirmed_invoice_revenue.quantize(Decimal("0.01"))),
            "usage_revenue": str(usage_revenue.quantize(Decimal("0.01"))),
            "subscription_count": sub_count,
            "active_subscriptions": active_count,
            "tier_distribution": tier_dist,
            "revenue_by_tier": {t: str(amt.quantize(Decimal("0.01"))) for t, amt in revenue_by_tier.items()},
        }

    def _get_tier_distribution_locked(self) -> Dict[str, int]:
        distribution: Dict[str, int] = {}
        for sub in self.active_subscriptions.values():
            t = sub.tier.value
            distribution[t] = distribution.get(t, 0) + 1
        return distribution
