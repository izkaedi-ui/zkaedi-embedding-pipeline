"""
managed_provider.py — Production Managed Secret Provider
=========================================================
Strict production secret provider enforcing minimum entropy (>= 32 bytes),
prohibiting dev defaults, supporting key rotation overlap, and failing closed on startup.
"""

import os
import re
from datetime import datetime, timezone
from typing import Optional, Dict, Union, Tuple
from src.secrets.provider import (
    SecretProvider,
    SecretVersion,
    ManagedSecretRecord,
    SecretEntropyError,
    SecretNotFoundError,
    SecretVersionNotFoundError,
)
from monetization_security import verify_secret_entropy

_VERSION_RE = re.compile(r"^v(\d+)$")


def _version_sort_key(version: str) -> Tuple[int, Union[int, str]]:
    """Sorts secret version tags semantically so 'v10' > 'v2'."""
    match = _VERSION_RE.fullmatch(version)
    if match:
        return (1, int(match.group(1)))
    return (0, version)


class ManagedProductionSecretProvider(SecretProvider):
    def __init__(self, key_store: Optional[Dict[str, Dict[str, Union[str, ManagedSecretRecord]]]] = None):
        """
        key_store format:
        {
          "API_KEY_SIGNING_SECRET": {"v1": "val1...", "v2": "val2..."},
        }
        """
        raw_store = {} if key_store is None else key_store
        self.store: Dict[str, Dict[str, ManagedSecretRecord]] = {}
        
        # Normalize raw strings into ManagedSecretRecord with permanent created_at timestamps
        now = datetime.now(timezone.utc)
        for secret_name, versions in raw_store.items():
            self.store[secret_name] = {}
            for v_tag, val in versions.items():
                if isinstance(val, ManagedSecretRecord):
                    self.store[secret_name][v_tag] = val
                else:
                    self.store[secret_name][v_tag] = ManagedSecretRecord(value=str(val), created_at=now, is_active=True)

        self._load_from_environment()

    def _load_from_environment(self) -> None:
        now = datetime.now(timezone.utc)
        for key in ["API_KEY_SIGNING_SECRET", "WEBHOOK_HMAC_KEY", "DATABASE_URL"]:
            val = os.getenv(key)
            if val and key not in self.store:
                self.store[key] = {"v1": ManagedSecretRecord(value=val, created_at=now, is_active=True)}

    def get_secret(self, name: str) -> str:
        version_obj = self.get_secret_version(name)
        return version_obj.value

    def get_secret_version(self, name: str, version: Optional[str] = None) -> SecretVersion:
        if name not in self.store or not self.store[name]:
            raise SecretNotFoundError(f"CRITICAL: Managed production secret '{name}' is missing. Fail-closed startup.")

        versions = self.store[name]
        if version:
            selected_version = version
        else:
            # Semantic numerical version selection (e.g. v10 > v2)
            active_versions = [v for v, rec in versions.items() if rec.is_active]
            candidate_list = active_versions if active_versions else list(versions.keys())
            selected_version = sorted(candidate_list, key=_version_sort_key)[-1]

        record = versions.get(selected_version)

        if not record:
            raise SecretVersionNotFoundError(f"CRITICAL: Secret '{name}' version '{selected_version}' not found.")

        # Minimum entropy check for production keys
        if name != "DATABASE_URL" and not verify_secret_entropy(record.value):
            raise SecretEntropyError(f"Entropy check failed: Secret '{name}' does not meet length/entropy rules.")

        return SecretVersion(
            name=name,
            version=selected_version,
            value=record.value,
            created_at=record.created_at,
            is_active=record.is_active
        )

