"""
key_manager.py — High-Entropy API Key Lifecycle Engine (Pepper Hardened)
========================================================================
Lifecycle: Generate -> Display once -> Pepper Hash -> Store Hash -> Authenticate -> Rotate -> Revoke
Raw API keys are NEVER logged or stored in database fields!
"""

import os
import hmac
import hashlib
import secrets
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Dict, Any

DEFAULT_KEY_PEPPER = "static_server_side_key_pepper_do_not_use_in_prod_99"
ID_REGEX = re.compile(r"^[a-zA-Z0-9_\-]+$")


def get_key_pepper() -> str:
    env = os.getenv("ENVIRONMENT", "development").lower()
    pepper = os.getenv("API_KEY_HASH_PEPPER")

    if env == "production":
        if not pepper:
            raise RuntimeError("CRITICAL SECURITY FAILURE: API_KEY_HASH_PEPPER environment variable missing in production!")
        if len(pepper) < 32:
            raise RuntimeError("CRITICAL SECURITY FAILURE: API_KEY_HASH_PEPPER must be at least 32 characters!")
        return pepper

    return pepper or DEFAULT_KEY_PEPPER


def validate_identifier(identifier: str, name: str = "ID") -> str:
    if not identifier or not str(identifier).strip():
        raise ValueError(f"{name} cannot be empty")
    clean = str(identifier).strip()
    if len(clean) > 128:
        raise ValueError(f"{name} exceeds maximum length of 128 characters")
    if not ID_REGEX.match(clean):
        raise ValueError(f"{name} contains invalid characters (must match alphanumeric, _, -)")
    return clean


@dataclass(frozen=True)
class RawIssuedKey:
    key_id: str
    customer_id: str
    raw_api_key: str
    key_hash: str
    key_prefix: str


@dataclass
class APIKeyRecord:
    id: str
    customer_id: str
    key_hash: str
    key_prefix: str
    status: str  # "active", "rotated", "revoked"
    created_at: datetime
    last_used_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    rotation_parent_id: Optional[str] = None

    def __repr__(self) -> str:
        return f"APIKeyRecord(id='{self.id}', customer='{self.customer_id}', prefix='{self.key_prefix}', status='{self.status}')"


def hash_api_key(raw_key: str) -> str:
    """Hash raw key using HMAC-SHA256 with server-side static pepper."""
    pepper = get_key_pepper()
    return hmac.new(pepper.encode("utf-8"), raw_key.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_api_key(raw_key: str, expected_hash: str) -> bool:
    """Constant-time verification of raw key against expected hash digest."""
    computed_hash = hash_api_key(raw_key)
    return hmac.compare_digest(computed_hash, expected_hash)


def generate_api_key(customer_id: str) -> RawIssuedKey:
    """Generate high-entropy URL-safe API key (32 bytes). Return raw key to display ONCE to user."""
    clean_cust = validate_identifier(customer_id, "customer_id")
    raw_secret = secrets.token_urlsafe(32)
    key_id = f"key_{secrets.token_hex(8)}"
    key_prefix = f"uf_live_{raw_secret[:8]}"
    key_hash = hash_api_key(raw_secret)

    return RawIssuedKey(
        key_id=key_id,
        customer_id=clean_cust,
        raw_api_key=raw_secret,
        key_hash=key_hash,
        key_prefix=key_prefix,
    )
