"""
provider.py — Secret Provider Abstraction & Protocol
====================================================
Defines SecretProvider interface and secret rotation capabilities.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Protocol


class SecretError(RuntimeError):
    """Base class for secret provider errors."""
    pass


class SecretEntropyError(SecretError, ValueError):
    """Raised when a secret fails minimum entropy or character length requirements."""
    pass


class SecretNotFoundError(SecretError, KeyError):
    """Raised when a requested secret name is missing from the provider."""
    pass


class SecretVersionNotFoundError(SecretError, KeyError):
    """Raised when a requested secret version is missing from the provider."""
    pass


@dataclass(frozen=True)
class ManagedSecretRecord:
    """Internal stored record holding plaintext value with permanent creation timestamp and activity status."""
    value: str = field(repr=False)
    created_at: datetime
    is_active: bool = True


@dataclass(frozen=True)
class SecretVersion:
    name: str
    version: str
    value: str = field(repr=False)
    created_at: datetime
    is_active: bool


class SecretProvider(Protocol):
    def get_secret(self, name: str) -> str: ...
    def get_secret_version(self, name: str, version: Optional[str] = None) -> SecretVersion: ...
