"""
checkpoint_publisher.py — External W3C DID Audit Checkpoint Publisher
=====================================================================
Formats HMAC-SHA256 audit chain checkpoints into W3C Verifiable Credentials
JSON schema (`did:key:...`) for immutable publishing.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Any
from domain.audit.hash_chain import AuditCheckpoint


@dataclass
class VerifiableCredentialCheckpoint:
    context: str
    id: str
    type: str
    issuer: str
    issuance_date: str
    credential_subject: Dict[str, Any]
    proof: Dict[str, str]


class AuditCheckpointPublisher:
    """Formats and exports audit checkpoints as W3C Verifiable Credentials."""

    def __init__(self, issuer_did: str = "did:key:z6MkpTHR1234567890"):
        self.issuer_did = issuer_did

    def publish_as_vc(self, checkpoint: AuditCheckpoint) -> VerifiableCredentialCheckpoint:
        vc_id = f"urn:uuid:audit_checkpoint_{checkpoint.last_sequence_number}"
        return VerifiableCredentialCheckpoint(
            context="https://www.w3.org/2018/credentials/v1",
            id=vc_id,
            type="AuditChainCheckpointCredential",
            issuer=self.issuer_did,
            issuance_date=checkpoint.timestamp,
            credential_subject={
                "last_sequence_number": checkpoint.last_sequence_number,
                "last_event_hash": checkpoint.last_event_hash,
            },
            proof={
                "type": "HmacSha256Signature2026",
                "signatureValue": checkpoint.signature,
            }
        )
