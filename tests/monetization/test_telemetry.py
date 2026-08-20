"""
test_telemetry.py — Telemetry & Metrics Unit Tests
===================================================
Covers structured JSON logging with context IDs, secret redaction,
and Prometheus metrics counters.
"""

import json
import logging
import pytest
from src.telemetry.logger import get_structured_logger, StructuredJsonFormatter
from src.telemetry.metrics import TelemetryMetricsRegistry, metrics_registry


def test_structured_json_logger_formatting():
    formatter = StructuredJsonFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=10,
        msg="Processing usage event",
        args=(),
        exc_info=None,
    )
    record.correlation_id = "corr_123"
    record.subscription_id = "sub_999"
    record.api_key = "uf_live_secret12345"

    output = formatter.format(record)
    parsed = json.loads(output)

    assert parsed["level"] == "INFO"
    assert parsed["message"] == "Processing usage event"
    assert parsed["correlation_id"] == "corr_123"
    assert parsed["subscription_id"] == "sub_999"
    assert parsed["api_key"] == "[REDACTED]"


def test_telemetry_metrics_registry():
    registry = TelemetryMetricsRegistry()
    registry.increment("usage_events_total")
    registry.increment("usage_events_total", 4)
    registry.increment("payment_replays_total")

    assert registry.get_value("usage_events_total") == 5
    assert registry.get_value("payment_replays_total") == 1

    prom_text = registry.export_prometheus_text()
    assert "usage_events_total 5" in prom_text
    assert "payment_replays_total 1" in prom_text
