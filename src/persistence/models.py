"""
models.py — SQLAlchemy ORM Persistence Models
===============================================
Defines database tables and uniqueness constraints for Subscriptions, Credentials,
Usage Events, and Append-Only Ledger Entries.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Column, String, Integer, Numeric, DateTime, Enum, Index, UniqueConstraint, ForeignKey, Boolean, Text
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class SubscriptionModel(Base):
    __tablename__ = "subscriptions"

    subscription_id = Column(String(64), primary_key=True)
    user_id = Column(String(64), nullable=False, index=True)
    tier = Column(String(32), nullable=False)
    billing_model = Column(String(32), nullable=False)
    status = Column(String(32), nullable=False, default="ACTIVE")
    monthly_limit = Column(Integer, nullable=False, default=1000)
    current_usage = Column(Integer, nullable=False, default=0)
    overage_rate_usd = Column(Numeric(10, 4), nullable=False, default=0.0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    credentials = relationship("CredentialModel", back_populates="subscription", cascade="all, delete-orphan")
    usage_events = relationship("UsageEventModel", back_populates="subscription", cascade="all, delete-orphan")
    ledger_entries = relationship("LedgerEntryModel", back_populates="subscription", cascade="all, delete-orphan")


class CredentialModel(Base):
    __tablename__ = "credentials"

    credential_id = Column(String(64), primary_key=True)
    subscription_id = Column(String(64), ForeignKey("subscriptions.subscription_id"), nullable=False, index=True)
    role = Column(String(32), nullable=False, default="API_CLIENT")
    token_hash = Column(String(128), nullable=False)
    is_revoked = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    revoked_at = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("credential_id", name="uq_credential_id"),
    )

    subscription = relationship("SubscriptionModel", back_populates="credentials")


class UsageEventModel(Base):
    __tablename__ = "usage_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    subscription_id = Column(String(64), ForeignKey("subscriptions.subscription_id"), nullable=False, index=True)
    usage_event_id = Column(String(128), nullable=False)
    component_name = Column(String(64), nullable=False)
    operation_count = Column(Integer, nullable=False)
    latency_ms = Column(Numeric(10, 3), nullable=False)
    cost_usd = Column(Numeric(10, 4), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("subscription_id", "usage_event_id", name="uq_sub_usage_event"),
    )

    subscription = relationship("SubscriptionModel", back_populates="usage_events")


class LedgerEntryModel(Base):
    __tablename__ = "ledger_entries"

    entry_id = Column(String(64), primary_key=True)
    subscription_id = Column(String(64), ForeignKey("subscriptions.subscription_id"), nullable=False, index=True)
    amount_usd = Column(Numeric(12, 4), nullable=False)
    entry_type = Column(String(32), nullable=False)
    payment_provider = Column(String(64), nullable=True)
    provider_reference = Column(String(128), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("payment_provider", "provider_reference", name="uq_provider_ref"),
    )

    subscription = relationship("SubscriptionModel", back_populates="ledger_entries")
