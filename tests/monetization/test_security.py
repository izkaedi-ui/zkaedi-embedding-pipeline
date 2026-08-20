"""
test_security.py — Monetization Security Unit Tests
===================================================
Covers secret loading, entropy checks, HMAC webhook signature generation & validation,
credential issuance/verification, and recursive log redaction.
"""

import os
import pytest
from monetization_security import (
    get_signing_secret,
    get_webhook_secret,
    issue_machine_credential,
    verify_credential,
    verify_webhook_signature,
    compute_webhook_signature,
    sanitize_for_logging,
    verify_secret_entropy,
)


def test_short_and_default_secrets_rejected_in_production(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("API_KEY_SIGNING_SECRET", "short_secret")

    with pytest.raises(RuntimeError, match="Entropy check failed"):
        get_signing_secret()

    monkeypatch.setenv("API_KEY_SIGNING_SECRET", "CHANGE_ME_DEFAULT_SECRET_1234567890123")
    with pytest.raises(RuntimeError, match="Entropy check failed"):
        get_signing_secret()


def test_entropy_verification_function():
    assert verify_secret_entropy("a_very_secure_high_entropy_secret_key_32bytes_long!") is True
    assert verify_secret_entropy("short") is False
    assert verify_secret_entropy("CHANGE_ME_NOW_1234567890123456789") is False


def test_webhook_secret_loading(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("WEBHOOK_HMAC_KEY", "dev_webhook_key_1234567890123456")
    secret = get_webhook_secret()
    assert secret == "dev_webhook_key_1234567890123456"

    monkeypatch.delenv("WEBHOOK_HMAC_KEY", raising=False)
    with pytest.raises(RuntimeError, match="WEBHOOK_HMAC_KEY"):
        get_webhook_secret()


def test_webhook_signature_success_and_tampering():
    secret = "a_very_secret_webhook_key_for_hmac_sha256_checks!"
    body = b'{"event": "payment.succeeded", "amount": 99.99}'
    sig = compute_webhook_signature(body, secret)

    # Success
    assert verify_webhook_signature(body, sig, secret) is True

    # Tampered body
    tampered_body = b'{"event": "payment.succeeded", "amount": 0.01}'
    assert verify_webhook_signature(tampered_body, sig, secret) is False

    # Tampered signature
    assert verify_webhook_signature(body, "invalid_sig_123", secret) is False


def test_machine_credential_issuance_and_verification(mock_dev_env):
    sub_id = "sub_test_security_001"
    token = issue_machine_credential(sub_id, role="API_CLIENT")
    assert isinstance(token, str)

    parsed = verify_credential(token)
    assert parsed["sub"] == sub_id
    assert parsed["role"] == "API_CLIENT"


def test_invalid_machine_credential_signature(mock_dev_env):
    sub_id = "sub_test_security_002"
    token = issue_machine_credential(sub_id, role="API_CLIENT")
    tampered = token[:-4] + "ffff"

    with pytest.raises(ValueError, match="Invalid credential signature"):
        verify_credential(tampered)


def test_recursive_log_redaction():
    payload = {
        "user_id": "user-123",
        "api_key": "secret_key_value_abc",
        "nested": {
            "password": "super_secret_password",
            "bearer_token": "bearer_abc123",
            "safe_field": 42
        },
        "list_items": [
            {"token": "token_123", "value": "ok"}
        ]
    }

    sanitized = sanitize_for_logging(payload)
    assert sanitized["api_key"] == "[REDACTED]"
    assert sanitized["nested"]["password"] == "[REDACTED]"
    assert sanitized["nested"]["bearer_token"] == "[REDACTED]"
    assert sanitized["nested"]["safe_field"] == 42
    assert sanitized["list_items"][0]["token"] == "[REDACTED]"
    assert sanitized["list_items"][0]["value"] == "ok"
