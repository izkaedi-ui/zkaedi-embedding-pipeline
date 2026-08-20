"""
test_openapi_contracts.py — OpenAPI Contract Validation Tests
=============================================================
Validates that contracts/openapi.yaml exists, is valid YAML, and contains all required API paths.
"""

import os
import yaml
import pytest


def test_openapi_yaml_contract_structure():
    contract_path = os.path.join(os.path.dirname(__file__), "..", "..", "contracts", "openapi.yaml")
    assert os.path.exists(contract_path), "contracts/openapi.yaml must exist"

    with open(contract_path, "r", encoding="utf-8") as f:
        spec = yaml.safe_load(f)

    assert spec["openapi"].startswith("3.0"), "OpenAPI spec must be 3.0.x"
    assert "paths" in spec

    required_endpoints = [
        "/subscriptions",
        "/credentials/rotate",
        "/credentials/revoke",
        "/usage-events",
        "/webhooks/{provider}",
        "/revenue/report",
        "/health/live",
        "/health/ready",
        "/metrics",
    ]

    for ep in required_endpoints:
        assert ep in spec["paths"], f"Endpoint '{ep}' must be defined in openapi.yaml"
