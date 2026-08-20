"""
metrics.py — Service Metrics & Observability Counters
======================================================
Prometheus formatted metric counters for usage, payment replays,
authorization denials, billing limits, and deployment health.
"""

import threading
from typing import Dict, Any


class TelemetryMetricsRegistry:
    """Thread-safe Prometheus metrics registry."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: Dict[str, int] = {
            "usage_events_total": 0,
            "usage_event_conflicts_total": 0,
            "payment_events_total": 0,
            "payment_replays_total": 0,
            "authorization_denials_total": 0,
            "billing_limit_exceeded_total": 0,
            "deployment_health_failures_total": 0,
            "rollback_failures_total": 0,
        }

    def increment(self, metric_name: str, value: int = 1) -> None:
        with self._lock:
            if metric_name in self._counters:
                self._counters[metric_name] += value
            else:
                self._counters[metric_name] = value

    def get_value(self, metric_name: str) -> int:
        with self._lock:
            return self._counters.get(metric_name, 0)

    def export_prometheus_text(self) -> str:
        with self._lock:
            lines = ["# HELP monetization service telemetry metrics", "# TYPE metric counter"]
            for name, val in sorted(self._counters.items()):
                lines.append(f"{name} {val}")
            return "\n".join(lines) + "\n"


metrics_registry = TelemetryMetricsRegistry()
