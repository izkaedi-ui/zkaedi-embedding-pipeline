"""
auth_lockout.py — Brute-Force Authentication Lockout Engine (API2)
===================================================================
Tracks failed authentication attempts and enforces exponential lockouts (5 failures = 15 minute lockout).
"""

import time
import threading
from typing import Dict, Tuple, Optional


class AuthLockoutManager:
    def __init__(self, max_attempts: int = 5, lockout_duration_sec: float = 900.0):
        self.max_attempts = max_attempts
        self.lockout_duration = lockout_duration_sec
        self.failed_attempts: Dict[str, int] = {}
        self.lockout_until: Dict[str, float] = {}
        self._lock = threading.Lock()

    def record_failure(self, identifier: str) -> Tuple[int, bool]:
        with self._lock:
            now = time.monotonic()

            # Check if currently locked out
            if identifier in self.lockout_until:
                if now < self.lockout_until[identifier]:
                    return self.failed_attempts.get(identifier, self.max_attempts), True

            attempts = self.failed_attempts.get(identifier, 0) + 1
            self.failed_attempts[identifier] = attempts

            is_locked = False
            if attempts >= self.max_attempts:
                self.lockout_until[identifier] = now + self.lockout_duration
                is_locked = True

            return attempts, is_locked

    def record_success(self, identifier: str) -> None:
        with self._lock:
            self.failed_attempts.pop(identifier, None)
            self.lockout_until.pop(identifier, None)

    def is_locked_out(self, identifier: str) -> Tuple[bool, float]:
        with self._lock:
            now = time.monotonic()
            if identifier in self.lockout_until:
                until = self.lockout_until[identifier]
                if now < until:
                    return True, round(until - now, 2)
                else:
                    self.lockout_until.pop(identifier, None)
                    self.failed_attempts.pop(identifier, None)

            return False, 0.0


# Global authentication lockout manager
auth_lockout = AuthLockoutManager(max_attempts=5, lockout_duration_sec=900.0)
