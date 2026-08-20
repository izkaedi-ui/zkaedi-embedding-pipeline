"""
token_bucket.py — Thread-Safe Token Bucket Rate Limiter
========================================================
High-performance sub-millisecond rate limiter protecting API endpoints
against brute-force key enumeration and DoS attacks.
"""

import time
import threading
from typing import Dict, Tuple


class TokenBucket:
    def __init__(self, capacity: int, refill_rate_per_sec: float):
        self.capacity = capacity
        self.refill_rate = refill_rate_per_sec
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()
        self._lock = threading.Lock()

    def consume(self, tokens_requested: int = 1) -> Tuple[bool, float]:
        """Consume requested tokens. Return (allowed: bool, retry_after_sec: float)."""
        with self._lock:
            now = time.monotonic()
            elapsed = now - self.last_refill
            self.tokens = min(float(self.capacity), self.tokens + elapsed * self.refill_rate)
            self.last_refill = now

            if self.tokens >= tokens_requested:
                self.tokens -= tokens_requested
                return True, 0.0

            needed = tokens_requested - self.tokens
            retry_after = needed / self.refill_rate if self.refill_rate > 0 else 60.0
            return False, round(retry_after, 2)


class RateLimiterRegistry:
    """Registry maintaining per-subject (key / IP) token buckets."""

    def __init__(self, default_capacity: int = 60, default_refill_rate: float = 1.0):
        self.default_capacity = default_capacity
        self.default_refill_rate = default_refill_rate
        self.buckets: Dict[str, TokenBucket] = {}
        self._lock = threading.Lock()

    def is_allowed(self, subject_id: str, tokens: int = 1) -> Tuple[bool, float]:
        with self._lock:
            if subject_id not in self.buckets:
                self.buckets[subject_id] = TokenBucket(self.default_capacity, self.default_refill_rate)
            bucket = self.buckets[subject_id]

        return bucket.consume(tokens)


# Global rate limiter instance
rate_limiter = RateLimiterRegistry(default_capacity=60, default_refill_rate=1.0)
