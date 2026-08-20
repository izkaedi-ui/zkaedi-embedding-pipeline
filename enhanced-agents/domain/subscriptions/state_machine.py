"""
state_machine.py — Subscription State Machine
==============================================
Enforces strict valid subscription status transitions:
  pending   -> active
  active    -> past_due
  active    -> canceled
  past_due  -> active
  past_due  -> suspended
  suspended -> active
  canceled  -> expired
"""

from enum import Enum
from typing import Dict, Set


class SubscriptionState(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    PAST_DUE = "past_due"
    SUSPENDED = "suspended"
    CANCELED = "canceled"
    EXPIRED = "expired"


VALID_TRANSITIONS: Dict[SubscriptionState, Set[SubscriptionState]] = {
    SubscriptionState.PENDING: {SubscriptionState.ACTIVE},
    SubscriptionState.ACTIVE: {SubscriptionState.PAST_DUE, SubscriptionState.CANCELED},
    SubscriptionState.PAST_DUE: {SubscriptionState.ACTIVE, SubscriptionState.SUSPENDED},
    SubscriptionState.SUSPENDED: {SubscriptionState.ACTIVE},
    SubscriptionState.CANCELED: {SubscriptionState.EXPIRED},
    SubscriptionState.EXPIRED: set(),
}


def transition_subscription_state(
    current_state: SubscriptionState,
    target_state: SubscriptionState,
) -> SubscriptionState:
    """Validate and transition subscription state, raising ValueError for invalid transitions."""
    if target_state not in VALID_TRANSITIONS.get(current_state, set()):
        raise ValueError(
            f"Invalid subscription state transition from '{current_state.value}' to '{target_state.value}'"
        )
    return target_state
