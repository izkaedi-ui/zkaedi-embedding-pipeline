"""
ledger.py — Ledger Repository Layer
====================================
Data access repository for Append-Only Financial Ledger Entries.
"""

from typing import Optional, List, Protocol
from sqlalchemy.orm import Session
from src.persistence.models import LedgerEntryModel


class LedgerRepositoryProtocol(Protocol):
    def get_by_provider_reference(self, provider: str, reference: str) -> Optional[LedgerEntryModel]: ...
    def save(self, entry: LedgerEntryModel) -> LedgerEntryModel: ...
    def list_all(self) -> List[LedgerEntryModel]: ...


class SQLLedgerRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_provider_reference(self, provider: str, reference: str) -> Optional[LedgerEntryModel]:
        return self.session.query(LedgerEntryModel).filter(
            LedgerEntryModel.payment_provider == provider,
            LedgerEntryModel.provider_reference == reference
        ).first()

    def save(self, entry: LedgerEntryModel) -> LedgerEntryModel:
        self.session.add(entry)
        self.session.flush()
        return entry

    def list_all(self) -> List[LedgerEntryModel]:
        return self.session.query(LedgerEntryModel).all()
