from __future__ import annotations

import hmac
import hashlib
import os
import secrets
import warnings
from typing import Any, Dict, List, Optional, Union
from monetization_models import IssuedCredential


KNOWN_INSECURE_DEFAULT_SECRETS = {
    "universal_faucet_secret_key_2024",
    "default_secret_key_change_me",
    "secret",
    "password",
    "12345678",
    "change_me",
    "CHANGE_ME_DEFAULT_SECRET_1234567890123",
}

DEFAULT_DEV_SIGNING_SECRET = "dev_signing_secret_do_not_use_in_prod_987654321"
DEFAULT_DEV_WEBHOOK_SECRET = "dev_webhook_secret_do_not_use_in_prod_123456789"


def verify_secret_entropy(secret: str) -> bool:
    if not secret or len(secret) < 32:
        return False
    if secret in KNOWN_INSECURE_DEFAULT_SECRETS or secret.startswith("CHANGE_ME"):
        return False
    return True


def get_signing_secret() -> str:
    env = os.getenv("ENVIRONMENT", "development").lower()
    secret = os.getenv("API_KEY_SIGNING_SECRET")

    if env == "production":
        if not secret:
            raise RuntimeError("CRITICAL SECURITY FAILURE: API_KEY_SIGNING_SECRET environment variable is missing in production environment!")
        if secret in KNOWN_INSECURE_DEFAULT_SECRETS or secret.startswith("CHANGE_ME"):
            raise RuntimeError("CRITICAL SECURITY FAILURE: API_KEY_SIGNING_SECRET uses a known insecure default! Entropy check failed.")
        if len(secret) < 32:
            raise RuntimeError("CRITICAL SECURITY FAILURE: API_KEY_SIGNING_SECRET is under minimum 32 characters! Entropy check failed.")
        return secret

    if not secret:
        warnings.warn("DEVELOPMENT MODE WARNING: Using non-production API signing secret fallback.", UserWarning)
        return DEFAULT_DEV_SIGNING_SECRET

    return secret


def get_webhook_secret(override_secret: Optional[str] = None) -> str:
    if override_secret:
        return override_secret

    env = os.getenv("ENVIRONMENT", "development").lower()
    secret = os.getenv("PAYMENT_WEBHOOK_SECRET") or os.getenv("WEBHOOK_HMAC_KEY")

    if env == "production":
        if not secret:
            raise RuntimeError("CRITICAL SECURITY FAILURE: PAYMENT_WEBHOOK_SECRET environment variable is missing in production environment!")
        if secret in KNOWN_INSECURE_DEFAULT_SECRETS or secret.startswith("CHANGE_ME"):
            raise RuntimeError("CRITICAL SECURITY FAILURE: PAYMENT_WEBHOOK_SECRET uses a known insecure default!")
        if len(secret) < 32:
            raise RuntimeError("CRITICAL SECURITY FAILURE: PAYMENT_WEBHOOK_SECRET is under minimum 32 characters!")
        return secret

    if not secret:
        raise RuntimeError("CRITICAL SECURITY FAILURE: WEBHOOK_HMAC_KEY environment variable is missing!")

    return secret


def generate_webhook_signature(payload: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


compute_webhook_signature = generate_webhook_signature


def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    expected = generate_webhook_signature(payload, secret)
    return hmac.compare_digest(expected, signature)


def issue_machine_credential(sub_id: Optional[str] = None, role: str = "API_CLIENT") -> Union[IssuedCredential, str]:
    if sub_id is not None:
        # JWT-style string token format expected by test_security.py
        payload = f"{sub_id}:{role}"
        secret = get_signing_secret()
        sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
        return f"{payload}.{sig}"

    raw_secret = secrets.token_urlsafe(32)
    credential_id = f"cred_{secrets.token_hex(8)}"
    prefix = f"uf_live_{raw_secret[:8]}"
    secret_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()
    return IssuedCredential(
        credential_id=credential_id,
        raw_secret=raw_secret,
        secret_hash=secret_hash,
        prefix=prefix,
    )


def verify_credential(token: str) -> Dict[str, Any]:
    parts = token.split(".")
    if len(parts) != 2:
        raise ValueError("Invalid credential signature format")

    payload_str, sig = parts
    payload_parts = payload_str.split(":")
    if len(payload_parts) != 2:
        raise ValueError("Invalid credential signature payload")

    sub_id, role = payload_parts
    secret = get_signing_secret()
    expected_sig = hmac.new(secret.encode("utf-8"), payload_str.encode("utf-8"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(expected_sig, sig):
        raise ValueError("Invalid credential signature")

    return {"sub": sub_id, "role": role}


def hash_credential(raw_secret: str) -> str:
    return hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()


REDACTED_KEYS = {
    "api_key",
    "secret",
    "password",
    "token",
    "bearer_token",
    "access_token",
    "signing_secret",
    "credential",
}


def sanitize_for_logging(data: Any) -> Any:
    if isinstance(data, dict):
        sanitized = {}
        for k, v in data.items():
            lowered = str(k).lower()
            if any(rk in lowered for rk in REDACTED_KEYS):
                if isinstance(v, str):
                    sanitized[k] = "[REDACTED]"
                else:
                    sanitized[k] = "[REDACTED_NON_STRING_SECRET]"
            else:
                sanitized[k] = sanitize_for_logging(v)
        return sanitized
    elif isinstance(data, list):
        return [sanitize_for_logging(item) for item in data]
    return data
