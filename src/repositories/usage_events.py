"""
usage_events.py — Usage Event Repository Layer
==============================================
Data access repository for Usage Events.
"""

from typing import Optional, Protocol
from sqlalchemy.orm import Session
from src.persistence.models import UsageEventModel


class UsageEventRepositoryProtocol(Protocol):
    def get_by_usage_event_id(self, subscription_id: str, usage_event_id: str) -> Optional[UsageEventModel]: ...
    def save(self, event: UsageEventModel) -> UsageEventModel: ...


class SQLUsageEventRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_usage_event_id(self, subscription_id: str, usage_event_id: str) -> Optional[UsageEventModel]:
        return self.session.query(UsageEventModel).filter(
            UsageEventModel.subscription_id == subscription_id,
            UsageEventModel.usage_event_id == usage_event_id
        ).first()

    def save(self, event: UsageEventModel) -> UsageEventModel:
        self.session.add(event)
        self.session.flush()
        return event
