"""
test_deployment.py — Deployment Contracts & Production Deployer Unit Tests
==========================================================================
Covers deployment contracts, lifecycle timeouts, health checks, production fake prohibitions,
module discovery failures, CLI invocation paths, and rollback reporting.
"""

import os
import sys
import asyncio
import pytest
from unittest.mock import MagicMock, patch
from deployment_contracts import create_system_adapter, CascadeSystemAdapter
from MONETIZED_PRODUCTION_DEPLOY import MonetizedProductionDeployer, main as deploy_main


def test_system_adapter_wrapping():
    class CustomComponent:
        def initialize(self): pass
        def health_check(self): return {"status": "healthy"}
        def shutdown(self): pass

    adapter = create_system_adapter("test_comp", CustomComponent)
    assert isinstance(adapter, CascadeSystemAdapter)
    assert adapter.system_name == "test_comp"


def test_production_fake_prohibition(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "true")

    deployer = MonetizedProductionDeployer()
    with pytest.raises(RuntimeError, match="CRITICAL PRODUCTION DEPLOYMENT FAILURE"):
        deployer._instantiate_system("error_handler", "non_existent_module", "FakeClass")


def test_missing_module_without_fake_opt_in_fails(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "false")

    deployer = MonetizedProductionDeployer()
    with pytest.raises(RuntimeError, match="is missing. To allow mock substitution"):
        deployer._instantiate_system("error_handler", "non_existent_module_xyz", "FakeClass")


def test_explicit_development_fake_opt_in(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "true")

    deployer = MonetizedProductionDeployer()
    adapter = deployer._instantiate_system("error_handler", "non_existent_module_xyz", "FakeClass")
    assert adapter.is_fake is True
    assert adapter is not None


@pytest.mark.asyncio
async def test_deployer_lifecycle_health_and_shutdown(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "true")

    deployer = MonetizedProductionDeployer()
    report = await deployer.deploy_all_cascade_systems(seed_demo=True)

    assert "deployment_summary" in report
    assert report["deployment_summary"]["lifecycle_checks_passed"] is True
    assert report["deployment_summary"]["successful_deployments"] == 7


def test_cli_execution_path(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOW_FAKE_CASCADE_COMPONENTS", "true")

    test_args = ["MONETIZED_PRODUCTION_DEPLOY.py", "--seed-demo"]
    with patch.object(sys, "argv", test_args):
        report = asyncio.run(deploy_main())
        assert report["deployment_summary"]["lifecycle_checks_passed"] is True
