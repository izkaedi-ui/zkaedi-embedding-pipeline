"""
hash_chain.py — Cryptographic Audit Hash Chain Engine (Checkpoint Signed)
========================================================================
Answers: "Who or what performed which action, and was the history altered?"
Uses SHA-256 canonical JSON serialization with stable key ordering and checkpoint HMAC signatures.
"""

import hmac
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from monetization_security import sanitize_for_logging

GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"


@dataclass
class AuditRecord:
    sequence_number: int
    event_id: str
    occurred_at: str
    actor_type: str
    actor_id: str
    action: str
    target_type: str
    target_id: str
    request_id: str
    sanitized_payload: Dict[str, Any]
    previous_hash: str
    event_hash: str


@dataclass
class AuditCheckpoint:
    last_sequence_number: int
    last_event_hash: str
    timestamp: str
    signature: str


def compute_canonical_audit_hash(
    version: str,
    sequence_number: int,
    event_id: str,
    occurred_at: str,
    actor_type: str,
    actor_id: str,
    action: str,
    target_type: str,
    target_id: str,
    request_id: str,
    sanitized_payload: Dict[str, Any],
    previous_hash: str,
) -> str:
    """Compute deterministic SHA-256 digest over canonical JSON representation."""
    canonical_dict = {
        "version": version,
        "sequence_number": sequence_number,
        "event_id": event_id,
        "occurred_at": occurred_at,
        "actor_type": actor_type,
        "actor_id": actor_id,
        "action": action,
        "target_type": target_type,
        "target_id": target_id,
        "request_id": request_id,
        "sanitized_payload": sanitized_payload,
        "previous_hash": previous_hash,
    }
    canonical_bytes = json.dumps(canonical_dict, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical_bytes).hexdigest()


class AuditHashChain:
    """Tamper-evident append-only cryptographic audit hash chain with signed checkpoints."""

    def __init__(self) -> None:
        self.chain: List[AuditRecord] = []
        self.checkpoints: List[AuditCheckpoint] = []

    def append_event(
        self,
        event_id: str,
        actor_type: str,
        actor_id: str,
        action: str,
        target_type: str,
        target_id: str,
        request_id: str,
        raw_payload: Dict[str, Any],
        occurred_at: Optional[str] = None,
    ) -> AuditRecord:
        seq = len(self.chain) + 1
        prev_hash = self.chain[-1].event_hash if self.chain else GENESIS_HASH
        timestamp = occurred_at or datetime.now(timezone.utc).isoformat()
        sanitized = sanitize_for_logging(raw_payload)

        event_hash = compute_canonical_audit_hash(
            version="1.0.0",
            sequence_number=seq,
            event_id=event_id,
            occurred_at=timestamp,
            actor_type=actor_type,
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            request_id=request_id,
            sanitized_payload=sanitized,
            previous_hash=prev_hash,
        )

        record = AuditRecord(
            sequence_number=seq,
            event_id=event_id,
            occurred_at=timestamp,
            actor_type=actor_type,
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            request_id=request_id,
            sanitized_payload=sanitized,
            previous_hash=prev_hash,
            event_hash=event_hash,
        )
        self.chain.append(record)
        return record

    def sign_checkpoint(self, checkpoint_key: str) -> AuditCheckpoint:
        """Create HMAC-SHA256 signature checkpoint over latest chain state."""
        if not self.chain:
            raise RuntimeError("Cannot sign checkpoint on empty audit chain")

        last_record = self.chain[-1]
        now_str = datetime.now(timezone.utc).isoformat()
        checkpoint_data = f"{last_record.sequence_number}:{last_record.event_hash}:{now_str}"
        sig = hmac.new(checkpoint_key.encode("utf-8"), checkpoint_data.encode("utf-8"), hashlib.sha256).hexdigest()

        checkpoint = AuditCheckpoint(
            last_sequence_number=last_record.sequence_number,
            last_event_hash=last_record.event_hash,
            timestamp=now_str,
            signature=sig,
        )
        self.checkpoints.append(checkpoint)
        return checkpoint

    def verify_checkpoint_signature(self, checkpoint: AuditCheckpoint, checkpoint_key: str) -> bool:
        """Verify HMAC-SHA256 signature of a checkpoint in constant time."""
        data = f"{checkpoint.last_sequence_number}:{checkpoint.last_event_hash}:{checkpoint.timestamp}"
        expected_sig = hmac.new(checkpoint_key.encode("utf-8"), data.encode("utf-8"), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected_sig, checkpoint.signature)

    def verify_chain(self) -> bool:
        expected_previous_hash = GENESIS_HASH
        expected_sequence = 1

        for record in self.chain:
            if record.sequence_number != expected_sequence:
                return False

            if record.previous_hash != expected_previous_hash:
                return False

            computed = compute_canonical_audit_hash(
                version="1.0.0",
                sequence_number=record.sequence_number,
                event_id=record.event_id,
                occurred_at=record.occurred_at,
                actor_type=record.actor_type,
                actor_id=record.actor_id,
                action=record.action,
                target_type=record.target_type,
                target_id=record.target_id,
                request_id=record.request_id,
                sanitized_payload=record.sanitized_payload,
                previous_hash=record.previous_hash,
            )

            if computed != record.event_hash:
                return False

            expected_previous_hash = record.event_hash
            expected_sequence += 1

        return True
