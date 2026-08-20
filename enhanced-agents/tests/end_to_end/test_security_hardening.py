"""
test_security_hardening.py — Ultra Security Hardening Verification Tests
==========================================================================
Covers peppered key digests, token bucket rate limiting, audit checkpoint signing,
and ID sanitization.
"""

import pytest
from domain.api_keys.key_manager import generate_api_key, hash_api_key, verify_api_key, validate_identifier
from domain.audit.hash_chain import AuditHashChain
from infrastructure.rate_limiting.token_bucket import TokenBucket, RateLimiterRegistry


def test_peppered_key_hashing_and_constant_time_verification():
    raw_key_info = generate_api_key("cus_sec_100")
    raw_key = raw_key_info.raw_api_key
    expected_hash = raw_key_info.key_hash

    # Correct key passes constant-time verification
    assert verify_api_key(raw_key, expected_hash) is True

    # Tampered key fails
    assert verify_api_key(raw_key[:-2] + "xx", expected_hash) is False


def test_identifier_sanitization_regex_and_length():
    assert validate_identifier("valid_user-123", "user_id") == "valid_user-123"

    # Invalid characters raise ValueError
    with pytest.raises(ValueError, match="contains invalid characters"):
        validate_identifier("user; DROP TABLE subscriptions;--", "user_id")

    # Exceeding length raises ValueError
    with pytest.raises(ValueError, match="exceeds maximum length"):
        validate_identifier("x" * 129, "user_id")


def test_token_bucket_rate_limiter():
    limiter = RateLimiterRegistry(default_capacity=5, default_refill_rate=1.0)
    subject = "key_ratelimit_test_01"

    # Consume capacity (5 tokens)
    for _ in range(5):
        allowed, retry_after = limiter.is_allowed(subject)
        assert allowed is True

    # 6th request is blocked with retry_after > 0
    allowed, retry_after = limiter.is_allowed(subject)
    assert allowed is False
    assert retry_after > 0.0


def test_audit_checkpoint_signature_signing_and_verification():
    chain = AuditHashChain()
    chain.append_event("evt_sec_1", "User", "usr_sec", "EXECUTE", "System", "sys_sec", "req_sec", {"data": 1})

    checkpoint_key = "offline_secure_audit_checkpoint_signing_key_32bytes!"
    checkpoint = chain.sign_checkpoint(checkpoint_key)

    assert checkpoint.last_sequence_number == 1
    assert chain.verify_checkpoint_signature(checkpoint, checkpoint_key) is True

    # Tampered signature fails verification
    assert chain.verify_checkpoint_signature(checkpoint, "wrong_checkpoint_key") is False
