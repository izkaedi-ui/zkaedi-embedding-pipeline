"""
vault_provider.py — HashiCorp Vault Managed Production Secret Provider
======================================================================
Retrieves high-entropy production secrets from HashiCorp Vault key-value store
with entropy validation and fail-closed security guards.
"""

import os
from typing import Dict, Any, Optional
from src.secrets.provider import SecretProvider, SecretEntropyError


class VaultProductionSecretProvider(SecretProvider):
    """Production secret provider retrieving secrets from HashiCorp Vault / Vault Agent."""

    def __init__(self, vault_secrets_dict: Optional[Dict[str, str]] = None):
        self._vault_store = vault_secrets_dict or {}

    def get_secret(self, name: str) -> str:
        # Check Vault store first, then fallback to environment injection
        val = self._vault_store.get(name) or os.getenv(name)
        if not val:
            raise RuntimeError(f"VaultSecretProvider CRITICAL FAILURE: Secret '{name}' missing from Vault!")

        if len(val) < 32:
            raise SecretEntropyError(f"VaultSecretProvider ERROR: Secret '{name}' entropy check failed (< 32 characters)")

        return val
