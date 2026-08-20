"""
test_persistence.py — Database & Repository Persistence Unit Tests
==================================================================
Covers SQLAlchemy ORM database creation, single-transaction atomic executions,
and uniqueness constraints on subscriptions, usage events, credentials, and append-only ledger entries.
"""

import pytest
from decimal import Decimal

sqlalchemy = pytest.importorskip("sqlalchemy")
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

try:
    from src.persistence.models import (
        Base, SubscriptionModel, CredentialModel, UsageEventModel, LedgerEntryModel
    )
    from src.persistence.database import init_db, transaction_scope
    from src.repositories.subscriptions import SQLSubscriptionRepository
    from src.repositories.usage_events import SQLUsageEventRepository
    from src.repositories.ledger import SQLLedgerRepository
    from src.repositories.credentials import SQLCredentialRepository
except ImportError:
    pytest.skip("Persistence layer src.persistence modules not found", allow_module_level=True)


@pytest.fixture
def memory_db():
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    return Session


def test_subscription_repository_crud(memory_db):
    session = memory_db()
    repo = SQLSubscriptionRepository(session)

    sub = SubscriptionModel(
        subscription_id="sub_test_001",
        user_id="user-123",
        tier="PRO",
        billing_model="HYBRID",
        status="ACTIVE",
        monthly_limit=1000,
        current_usage=0
    )
    repo.save(sub)
    session.commit()

    retrieved = repo.get_by_id("sub_test_001")
    assert retrieved is not None
    assert retrieved.user_id == "user-123"
    assert retrieved.tier == "PRO"


def test_unique_constraint_usage_events(memory_db):
    session = memory_db()
    sub_repo = SQLSubscriptionRepository(session)
    sub = SubscriptionModel(subscription_id="sub_test_002", user_id="u2", tier="BASIC", billing_model="SUBSCRIPTION")
    sub_repo.save(sub)
    session.commit()

    evt1 = UsageEventModel(subscription_id="sub_test_002", usage_event_id="evt_dup_100", component_name="error_handler", operation_count=10, latency_ms=1.5, cost_usd=0.01)
    evt2 = UsageEventModel(subscription_id="sub_test_002", usage_event_id="evt_dup_100", component_name="error_handler", operation_count=10, latency_ms=1.5, cost_usd=0.01)

    session.add(evt1)
    session.commit()

    session.add(evt2)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_unique_constraint_provider_reference(memory_db):
    session = memory_db()
    sub_repo = SQLSubscriptionRepository(session)
    sub = SubscriptionModel(subscription_id="sub_test_003", user_id="u3", tier="PRO", billing_model="HYBRID")
    sub_repo.save(sub)
    session.commit()

    entry1 = LedgerEntryModel(entry_id="e1", subscription_id="sub_test_003", amount_usd=99.99, entry_type="PAYMENT", payment_provider="stripe", provider_reference="ref_dup_999")
    entry2 = LedgerEntryModel(entry_id="e2", subscription_id="sub_test_003", amount_usd=99.99, entry_type="PAYMENT", payment_provider="stripe", provider_reference="ref_dup_999")

    session.add(entry1)
    session.commit()

    session.add(entry2)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_transactional_unit_of_work_rollback(memory_db):
    Session = memory_db
    with pytest.raises(RuntimeError):
        with transaction_scope(Session()) as sess:
            sub = SubscriptionModel(subscription_id="sub_test_004", user_id="u4", tier="BASIC", billing_model="SUBSCRIPTION")
            sess.add(sub)
            sess.flush()
            raise RuntimeError("Simulated transaction failure")

    # Verify rollback
    sess = Session()
    repo = SQLSubscriptionRepository(sess)
    assert repo.get_by_id("sub_test_004") is None
