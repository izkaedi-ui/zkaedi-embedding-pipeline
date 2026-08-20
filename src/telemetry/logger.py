"""
logger.py — Structured Telemetry & Log Sanitization
===================================================
JSON formatted logging with correlation IDs, request IDs,
subscription IDs, and automatic sensitive PII/secret redaction.
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from monetization_security import sanitize_for_logging


class StructuredJsonFormatter(logging.Formatter):
    """Logging formatter outputting structured JSON lines with PII redaction."""

    STANDARD_FIELDS = {
        "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
        "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
        "created", "msecs", "relativeCreated", "thread", "threadName",
        "processName", "process", "message"
    }

    def format(self, record: logging.LogRecord) -> str:
        log_entry: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Include custom extra attributes attached to the LogRecord
        for k, v in record.__dict__.items():
            if k not in self.STANDARD_FIELDS:
                log_entry[k] = v

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        # Apply deep sanitization to ensure secrets/PII never leak to log aggregators
        sanitized_entry = sanitize_for_logging(log_entry)
        return json.dumps(sanitized_entry)


def get_structured_logger(name: str = "monetization_telemetry") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(StructuredJsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
