"""
dev_provider.py — Development Environment Secret Provider
==========================================================
Reads secrets from environment variables or fallback values for local development.
"""

import os
from datetime import datetime, timezone
from typing import Optional
from src.secrets.provider import SecretProvider, SecretVersion


class DevSecretProvider(SecretProvider):
    def __init__(self, secrets_dict: Optional[dict] = None):
        self.secrets = secrets_dict or {}

    def get_secret(self, name: str) -> str:
        if name in self.secrets:
            return self.secrets[name]
        val = os.getenv(name)
        if val:
            return val
        raise KeyError(f"Secret '{name}' not found in development environment")

    def get_secret_version(self, name: str, version: Optional[str] = None) -> SecretVersion:
        val = self.get_secret(name)
        return SecretVersion(
            name=name,
            version=version or "v1",
            value=val,
            created_at=datetime.now(timezone.utc),
            is_active=True
        )
