"""
router.py — Canary & Shadow Deployment Traffic Router
=====================================================
Manages weighted traffic splits between stable and canary releases (95% / 5%),
shadow traffic execution, and automatic rollback on error rate spikes.
"""

import random
from dataclasses import dataclass
from typing import Dict, Any, Tuple


@dataclass
class DeploymentMetrics:
    total_requests: int = 0
    errors: int = 0
    p95_latency_ms: float = 0.0

    @property
    def error_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.errors / self.total_requests


class CanaryDeploymentRouter:
    """Traffic router directing requests to stable vs canary deployments with automated circuit breaking."""

    def __init__(self, canary_weight: float = 0.05, max_error_rate_threshold: float = 0.01):
        self.canary_weight = canary_weight  # 5% canary traffic
        self.max_error_rate = max_error_rate_threshold
        self.stable_metrics = DeploymentMetrics()
        self.canary_metrics = DeploymentMetrics()
        self.canary_aborted = False

    def route_request(self) -> str:
        """Return target release string: 'stable' or 'canary'."""
        if self.canary_aborted or self.canary_weight <= 0.0:
            return "stable"

        # Check if canary error rate breached threshold
        if self.canary_metrics.total_requests >= 10 and self.canary_metrics.error_rate > self.max_error_rate:
            self.canary_aborted = True
            return "stable"

        if random.random() < self.canary_weight:
            return "canary"
        return "stable"

    def record_response(self, target: str, is_error: bool, latency_ms: float) -> None:
        metrics = self.canary_metrics if target == "canary" else self.stable_metrics
        metrics.total_requests += 1
        if is_error:
            metrics.errors += 1
        metrics.p95_latency_ms = max(metrics.p95_latency_ms, latency_ms)

        if target == "canary" and metrics.total_requests >= 10 and metrics.error_rate > self.max_error_rate:
            self.canary_aborted = True
