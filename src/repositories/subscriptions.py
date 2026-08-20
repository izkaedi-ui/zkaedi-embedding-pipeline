"""
subscriptions.py — Subscription Repository Layer
=================================================
Data access repository for Subscriptions.
"""

from typing import Optional, Protocol
from sqlalchemy.orm import Session
from src.persistence.models import SubscriptionModel


class SubscriptionRepositoryProtocol(Protocol):
    def get_by_id(self, subscription_id: str) -> Optional[SubscriptionModel]: ...
    def save(self, subscription: SubscriptionModel) -> SubscriptionModel: ...


class SQLSubscriptionRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, subscription_id: str) -> Optional[SubscriptionModel]:
        return self.session.query(SubscriptionModel).filter(
            SubscriptionModel.subscription_id == subscription_id
        ).first()

    def save(self, subscription: SubscriptionModel) -> SubscriptionModel:
        self.session.add(subscription)
        self.session.flush()
        return subscription
