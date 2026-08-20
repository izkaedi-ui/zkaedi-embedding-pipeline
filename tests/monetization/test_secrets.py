"""
test_secrets.py — Managed Secret Provider Unit Tests
=====================================================
Covers DevSecretProvider and ManagedProductionSecretProvider with fail-closed checks.
"""

import pytest

try:
    from src.secrets.dev_provider import DevSecretProvider
    from src.secrets.managed_provider import ManagedProductionSecretProvider
    from src.secrets.provider import SecretError, SecretNotFoundError, SecretEntropyError
except ImportError:
    pytest.skip("src.secrets modules not yet present", allow_module_level=True)


def test_dev_secret_provider():
    provider = DevSecretProvider({"MY_KEY": "dev_val_123"})
    assert provider.get_secret("MY_KEY") == "dev_val_123"

    ver = provider.get_secret_version("MY_KEY")
    assert ver.name == "MY_KEY"
    assert ver.value == "dev_val_123"
    assert ver.is_active is True


def test_managed_production_secret_provider_success():
    high_entropy_key = "a_very_secret_high_entropy_production_signing_key_32bytes!"
    provider = ManagedProductionSecretProvider({
        "API_KEY_SIGNING_SECRET": {"v1": high_entropy_key}
    })

    val = provider.get_secret("API_KEY_SIGNING_SECRET")
    assert val == high_entropy_key


def test_managed_production_secret_provider_missing_secret_fails_closed(monkeypatch):
    monkeypatch.delenv("API_KEY_SIGNING_SECRET", raising=False)
    monkeypatch.delenv("WEBHOOK_HMAC_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    provider = ManagedProductionSecretProvider({})

    with pytest.raises(RuntimeError, match="CRITICAL: Managed production secret 'API_KEY_SIGNING_SECRET' is missing"):
        provider.get_secret("API_KEY_SIGNING_SECRET")


def test_managed_production_secret_provider_low_entropy_fails_closed(monkeypatch):
    monkeypatch.delenv("API_KEY_SIGNING_SECRET", raising=False)
    provider = ManagedProductionSecretProvider({
        "API_KEY_SIGNING_SECRET": {"v1": "short_low_entropy"}
    })

    with pytest.raises(RuntimeError, match="Entropy check failed"):
        provider.get_secret("API_KEY_SIGNING_SECRET")
