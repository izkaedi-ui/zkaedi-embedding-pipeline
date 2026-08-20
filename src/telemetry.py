"""
telemetry.py — Structured Telemetry, Metrics & Redacted Logging
================================================================
Provides structured JSON logging with correlation IDs and Prometheus-compatible metrics counters.
Redacts all sensitive tokens, secrets, and raw authorization headers.
"""

import json
import logging
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from monetization_security import sanitize_for_logging


class StructuredJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Include structured context if present
        if hasattr(record, "correlation_id"):
            log_data["correlation_id"] = getattr(record, "correlation_id")
        if hasattr(record, "request_id"):
            log_data["request_id"] = getattr(record, "request_id")
        if hasattr(record, "subscription_id"):
            log_data["subscription_id"] = getattr(record, "subscription_id")
        if hasattr(record, "provider_event_id"):
            log_data["provider_event_id"] = getattr(record, "provider_event_id")
        if hasattr(record, "details"):
            log_data["details"] = sanitize_for_logging(getattr(record, "details"))

        return json.dumps(log_data)


def get_logger(name: str = "monetization") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(StructuredJsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


class MetricsCollector:
    """Prometheus-compatible in-memory metric counters."""
    def __init__(self):
        self.counters: Dict[str, int] = {
            "usage_events_total": 0,
            "usage_event_conflicts_total": 0,
            "payment_events_total": 0,
            "payment_replays_total": 0,
            "authorization_denials_total": 0,
            "billing_limit_exceeded_total": 0,
            "deployment_health_failures_total": 0,
            "rollback_failures_total": 0,
        }

    def increment(self, metric_name: str, amount: int = 1):
        if metric_name not in self.counters:
            self.counters[metric_name] = 0
        self.counters[metric_name] += amount

    def get_metrics_summary(self) -> Dict[str, int]:
        return dict(self.counters)

    def render_prometheus(self) -> str:
        lines = []
        for name, value in sorted(self.counters.items()):
            lines.append(f"# TYPE {name} counter")
            lines.append(f"{name} {value}")
        return "\n".join(lines) + "\n"


@contextmanager
def timer_scope():
    """Context manager yielding elapsed time in milliseconds."""
    start = time.perf_counter()
    res = {"elapsed_ms": 0.0}
    try:
        yield res
    finally:
        res["elapsed_ms"] = (time.perf_counter() - start) * 1000.0


metrics = MetricsCollector()

