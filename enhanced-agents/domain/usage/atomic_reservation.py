"""
atomic_reservation.py — Atomic Usage Reservation Engine
=========================================================
Prevents concurrency quota breaches by reserving usage BEFORE expensive operations begin.
"""

import threading
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional, Tuple, Set


@dataclass
class UsagePeriod:
    customer_id: str
    subscription_id: str
    period_start: datetime
    period_end: datetime
    included_units: int
    committed_units: int = 0
    reserved_units: int = 0
    permitted_overage_units: int = 0
    version: int = 1


@dataclass(frozen=True)
class UsageReservation:
    reservation_id: str
    customer_id: str
    subscription_id: str
    requested_units: int
    idempotency_key: str
    created_at: datetime
    status: str  # "reserved", "committed", "released"


class AtomicUsageTracker:
    """In-Memory Atomic Usage Reservation tracker enforcing capacity limits & idempotency."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.usage_periods: Dict[str, UsagePeriod] = {}  # key: subscription_id
        self.reservations: Dict[Tuple[str, str], UsageReservation] = {}  # key: (subscription_id, idempotency_key)

    def register_period(self, period: UsagePeriod) -> None:
        with self._lock:
            self.usage_periods[period.subscription_id] = period

    def reserve(
        self,
        customer_id: str,
        subscription_id: str,
        requested_units: int,
        idempotency_key: str,
        reservation_id: str,
        now: datetime,
    ) -> UsageReservation:
        if requested_units <= 0:
            raise ValueError("requested_units must be greater than zero")

        scoped_key = (subscription_id, idempotency_key)

        with self._lock:
            # Check idempotency
            existing = self.reservations.get(scoped_key)
            if existing is not None:
                if existing.requested_units != requested_units:
                    raise ValueError(f"Idempotency conflict: idempotency_key '{idempotency_key}' reused with different requested units")
                return existing

            period = self.usage_periods.get(subscription_id)
            if not period:
                raise KeyError(f"No active usage period found for subscription '{subscription_id}'")

            max_allowed = period.included_units + period.permitted_overage_units
            if period.committed_units + period.reserved_units + requested_units > max_allowed:
                raise ValueError(
                    f"Monthly quota limit exceeded: committed ({period.committed_units}) + reserved ({period.reserved_units}) + requested ({requested_units}) > max ({max_allowed})"
                )

            # Atomically reserve
            period.reserved_units += requested_units
            period.version += 1

            reservation = UsageReservation(
                reservation_id=reservation_id,
                customer_id=customer_id,
                subscription_id=subscription_id,
                requested_units=requested_units,
                idempotency_key=idempotency_key,
                created_at=now,
                status="reserved",
            )
            self.reservations[scoped_key] = reservation
            return reservation

    def commit(self, subscription_id: str, idempotency_key: str, actual_units: int) -> None:
        if actual_units < 0:
            raise ValueError("actual_units cannot be negative")

        scoped_key = (subscription_id, idempotency_key)

        with self._lock:
            reservation = self.reservations.get(scoped_key)
            if not reservation or reservation.status != "reserved":
                return

            period = self.usage_periods.get(subscription_id)
            if period:
                period.reserved_units = max(0, period.reserved_units - reservation.requested_units)
                period.committed_units += actual_units
                period.version += 1

            # Update reservation status
            new_res = UsageReservation(
                reservation_id=reservation.reservation_id,
                customer_id=reservation.customer_id,
                subscription_id=reservation.subscription_id,
                requested_units=reservation.requested_units,
                idempotency_key=reservation.idempotency_key,
                created_at=reservation.created_at,
                status="committed",
            )
            self.reservations[scoped_key] = new_res

    def release(self, subscription_id: str, idempotency_key: str) -> None:
        scoped_key = (subscription_id, idempotency_key)

        with self._lock:
            reservation = self.reservations.get(scoped_key)
            if not reservation or reservation.status != "reserved":
                return

            period = self.usage_periods.get(subscription_id)
            if period:
                period.reserved_units = max(0, period.reserved_units - reservation.requested_units)
                period.version += 1

            new_res = UsageReservation(
                reservation_id=reservation.reservation_id,
                customer_id=reservation.customer_id,
                subscription_id=reservation.subscription_id,
                requested_units=reservation.requested_units,
                idempotency_key=reservation.idempotency_key,
                created_at=reservation.created_at,
                status="released",
            )
            self.reservations[scoped_key] = new_res
