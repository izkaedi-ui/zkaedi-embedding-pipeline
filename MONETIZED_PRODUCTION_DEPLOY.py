#!/usr/bin/env python3
"""
🚀 MONETIZED CASCADE DEPLOYMENT (Phase 1 Hardened Engine v2.4)
"""

import os
import sys
import json
import asyncio
import logging
import argparse
from typing import Dict, List, Optional, Any
from datetime import timezone

from monetization_models import (
    SubscriptionTier,
    BillingModel,
    SubscriptionStatus,
    utc_now,
)
from monetization_security import get_signing_secret, sanitize_for_logging
from monetization_manager import MonetizationManager
from deployment_contracts import (
    DeployableSystem,
    CascadeSystemAdapter,
    create_system_adapter,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("monetized_production_deploy")


class MonetizedProductionDeployer:
    def __init__(self) -> None:
        self.monetization = MonetizationManager()
        self.cascade_systems: Dict[str, CascadeSystemAdapter] = {}
        self.deployment_status: Dict[str, str] = {}
        self.performance_metrics: Dict[str, Any] = {}

    async def deploy_all_cascade_systems(self, seed_demo: bool = False) -> Dict[str, Any]:
        env = os.getenv("ENVIRONMENT", "development").lower()
        logger.info("🚀 MONETIZED CASCADE DEPLOYMENT INITIALIZING")
        logger.info("==================================================")
        logger.info(f"Environment: {env.upper()}")
        logger.info(f"Deployment Time (UTC): {utc_now().isoformat()}")

        signing_secret = get_signing_secret()

        systems_to_deploy = [
            ("error_handler", "cascade_error_handler", "CascadeErrorHandler"),
            ("fallback_system", "cascade_fallback_system", "CascadingFallbackSystem"),
            ("circuit_breaker", "cascade_circuit_breaker", "CascadeCircuitBreaker"),
            ("drift_detection", "cascade_drift_detection", "CascadeDriftDetection"),
            ("quantum_simulation", "quantum_cascade_simulation", "QuantumCascadeSimulation"),
            ("control_plane", "cascade_control_plane_v4", "CascadeControlPlane"),
            ("auto_generator", "auto_cascade_generator", "AutoCascadeGenerator"),
        ]

        total_manifest_count = len(systems_to_deploy)
        deployment_results: Dict[str, Any] = {}
        initialized_systems: List[str] = []
        primary_failure: Optional[str] = None
        aborted = False

        for system_name, module_name, class_name in systems_to_deploy:
            if aborted:
                deployment_results[system_name] = {
                    "status": "not_attempted",
                    "reason": "blocked_by_prior_failure",
                }
                self.deployment_status[system_name] = "not_attempted"
                continue

            logger.info(f"🔧 Deploying system component: '{system_name}'...")
            adapter: Optional[CascadeSystemAdapter] = None
            try:
                adapter = self._instantiate_system(system_name, module_name, class_name)
                await adapter.initialize()

                health = await adapter.health_check()
                if health.get("status") != "healthy":
                    raise RuntimeError(f"Health check failed for '{system_name}': {health.get('reason', 'unhealthy')}")

                self.cascade_systems[system_name] = adapter
                self.deployment_status[system_name] = "deployed"
                initialized_systems.append(system_name)

                deployment_results[system_name] = {
                    "status": "deployed",
                    "provenance": {
                        "component_class": adapter.component_class,
                        "is_fake": adapter.is_fake,
                        "declared_module_version": adapter.declared_module_version,
                        "declared_build_id": adapter.declared_build_id,
                    },
                    "health": health,
                }
                logger.info(f"   ✅ '{system_name}' deployed successfully. [is_fake={adapter.is_fake}]")

            except Exception as e:
                primary_failure = f"Component '{system_name}' deployment failed: {str(e)}"
                logger.error(f"   ❌ {primary_failure}")
                self.deployment_status[system_name] = "failed"

                cleanup_info = {"attempted": False, "status": "not_needed"}
                if adapter is not None and system_name not in initialized_systems:
                    cleanup_info["attempted"] = True
                    try:
                        await adapter.shutdown()
                        cleanup_info["status"] = "succeeded"
                    except Exception as cleanup_err:
                        logger.error(f"Failed to clean up '{system_name}' after failed health check: {cleanup_err}")
                        cleanup_info["status"] = "failed"
                        cleanup_info["error"] = str(cleanup_err)

                deployment_results[system_name] = {
                    "status": "failed",
                    "error": str(e),
                    "cleanup": cleanup_info,
                }

                logger.warning(f"⚠️ Triggering deployment rollback due to failure in '{system_name}'...")
                rollback_errors = await self._rollback_deployments(initialized_systems, deployment_results)
                if rollback_errors:
                    deployment_results["_rollback_errors"] = rollback_errors
                aborted = True

        if seed_demo:
            if env == "production":
                logger.warning("⚠️ Ignoring --seed-demo flag: Demo seeding is forbidden in production environment.")
            else:
                await self._seed_demo_subscriptions()

        report = self._generate_deployment_report(deployment_results, total_manifest_count, primary_failure)
        return report

    def _instantiate_system(self, system_name: str, module_name: str, class_name: str) -> CascadeSystemAdapter:
        env = os.getenv("ENVIRONMENT", "development").lower()
        allow_fake = os.getenv("ALLOW_FAKE_CASCADE_COMPONENTS", "false").lower() == "true"
        requested_root = module_name.split(".", 1)[0]
        
        try:
            import importlib
            mod = importlib.import_module(module_name)
        except ModuleNotFoundError as err:
            # Check root module to prevent masking missing transitive dependencies!
            if err.name not in {module_name, requested_root}:
                raise RuntimeError(
                    f"Module '{module_name}' exists but transitive dependency '{err.name}' is missing ({err})"
                ) from err

            if env == "production":
                raise RuntimeError(
                    f"CRITICAL PRODUCTION DEPLOYMENT FAILURE: Mandatory module '{module_name}' missing in production environment."
                ) from err

            if not allow_fake:
                raise RuntimeError(
                    f"Module '{module_name}' is missing. To allow mock substitution in development, set ALLOW_FAKE_CASCADE_COMPONENTS=true."
                ) from err

            logger.warning(f"DEV MODE WARNING: Missing module '{module_name}' ({err}). Creating mock adapter contract.")

            class MockCascadeComponent:
                def initialize(self) -> None:
                    pass

                def health_check(self) -> Dict[str, Any]:
                    return {"status": "healthy", "mock": True}

                def shutdown(self) -> None:
                    pass

            return create_system_adapter(system_name, MockCascadeComponent, is_fake=True)

        try:
            cls = getattr(mod, class_name)
        except AttributeError as attr_err:
            raise RuntimeError(f"Class '{class_name}' not found in module '{module_name}'") from attr_err

        return create_system_adapter(system_name, cls, is_fake=False)

    async def _rollback_deployments(
        self,
        system_names: List[str],
        deployment_results: Dict[str, Any],
    ) -> Dict[str, str]:
        rollback_errors: Dict[str, str] = {}
        for name in reversed(system_names):
            if name in self.cascade_systems:
                logger.info(f"   🛑 Rolling back '{name}'...")
                try:
                    await self.cascade_systems[name].shutdown()
                    del self.cascade_systems[name]
                    self.deployment_status[name] = "rolled_back"
                    if name in deployment_results and isinstance(deployment_results[name], dict):
                        deployment_results[name]["status"] = "rolled_back"
                except Exception as rollback_err:
                    err_msg = f"Rollback failed for '{name}': {rollback_err}"
                    logger.error(f"   ❌ {err_msg}")
                    rollback_errors[name] = str(rollback_err)
                    if name in deployment_results and isinstance(deployment_results[name], dict):
                        deployment_results[name]["status"] = "rollback_failed"
        return rollback_errors

    async def _seed_demo_subscriptions(self) -> None:
        logger.info("   📊 Seeding demo subscriptions (--seed-demo enabled)...")
        sample_users = [
            ("user_basic_1", SubscriptionTier.BASIC, BillingModel.SUBSCRIPTION),
            ("user_pro_1", SubscriptionTier.PRO, BillingModel.HYBRID),
            ("user_enterprise_1", SubscriptionTier.ENTERPRISE, BillingModel.USAGE_BASED),
        ]

        for user_id, tier, billing_model in sample_users:
            sub, cred = self.monetization.create_subscription(user_id, tier, billing_model)
            logger.info(f"      Created demo subscription [{sub.subscription_id[:8]}] for {user_id} ({tier.value})")

    def _generate_deployment_report(
        self,
        results: Dict[str, Any],
        total_manifest_count: int,
        primary_failure: Optional[str] = None,
    ) -> Dict[str, Any]:
        env = os.getenv("ENVIRONMENT", "development").lower()
        successful_deployments = sum(1 for r in results.values() if isinstance(r, dict) and r.get("status") == "deployed")
        success_rate = (successful_deployments / total_manifest_count * 100.0) if total_manifest_count > 0 else 0.0

        all_real = all(
            isinstance(r, dict) and r.get("provenance", {}).get("is_fake") is False
            for r in results.values()
            if isinstance(r, dict) and r.get("status") == "deployed"
        )

        lifecycle_checks_passed = (successful_deployments == total_manifest_count and primary_failure is None)

        is_production_release_eligible = (
            env == "production"
            and lifecycle_checks_passed
            and all_real
            and False
        )

        return {
            "deployment_summary": {
                "environment": env,
                "total_systems": total_manifest_count,
                "successful_deployments": successful_deployments,
                "success_rate": round(success_rate, 2),
                "deployment_time": utc_now().isoformat(),
                "primary_failure": primary_failure,
                "lifecycle_checks_passed": lifecycle_checks_passed,
                "is_production_release_eligible": is_production_release_eligible,
            },
            "system_status": sanitize_for_logging(results),
            "monetization_status": self.monetization.get_revenue_report(),
            "performance_metrics": self.performance_metrics,
        }


async def main() -> Dict[str, Any]:
    parser = argparse.ArgumentParser(description="Monetized Production Deployer")
    parser.add_argument("--seed-demo", action="store_true", help="Seed sample demo subscriptions for testing")
    args = parser.parse_args()

    deployer = MonetizedProductionDeployer()
    report = await deployer.deploy_all_cascade_systems(seed_demo=args.seed_demo)

    print("\n🎉 DEPLOYMENT EXECUTION SUMMARY")
    print("=" * 50)
    print(f"Environment: {report['deployment_summary']['environment'].upper()}")
    print(f"✅ Deployed: {report['deployment_summary']['successful_deployments']}/{report['deployment_summary']['total_systems']} systems")
    print(f"📊 Lifecycle Checks Passed: {report['deployment_summary']['lifecycle_checks_passed']}")
    print(f"💰 Net Recorded Ledger Amount: ${report['monetization_status']['total_revenue']}")
    print(f"👥 Active Subscriptions: {report['monetization_status']['active_subscriptions']}")
    print(f"Production Release Eligible: {report['deployment_summary']['is_production_release_eligible']}")

    return report


if __name__ == "__main__":
    asyncio.run(main())