"""
credentials.py — Credential Repository Layer
==============================================
Data access repository for API Credentials and machine tokens.
"""

from typing import Optional, Protocol
from sqlalchemy.orm import Session
from src.persistence.models import CredentialModel


class CredentialRepositoryProtocol(Protocol):
    def get_by_id(self, credential_id: str) -> Optional[CredentialModel]: ...
    def save(self, credential: CredentialModel) -> CredentialModel: ...


class SQLCredentialRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, credential_id: str) -> Optional[CredentialModel]:
        return self.session.query(CredentialModel).filter(
            CredentialModel.credential_id == credential_id
        ).first()

    def save(self, credential: CredentialModel) -> CredentialModel:
        self.session.add(credential)
        self.session.flush()
        return credential
