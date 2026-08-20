"""
orchestrator.py — Dependency-Ordered Topological Boot & Reverse Rollback Engine
================================================================================
Dependency Map:
  error_handler -> fallback_system -> circuit_breaker -> (drift_detection, quantum_simulation) -> control_plane -> auto_generator

Rollback Order (Reverse):
  auto_generator -> control_plane -> quantum_simulation -> drift_detection -> circuit_breaker -> fallback_system -> error_handler
"""

import asyncio
import logging
from typing import Dict, List, Tuple, Any, Optional
from deployment_contracts import CascadeSystemAdapter

logger = logging.getLogger("runtime_orchestrator")

BOOT_DEPENDENCY_ORDER = [
    "error_handler",
    "fallback_system",
    "circuit_breaker",
    "drift_detection",
    "quantum_simulation",
    "control_plane",
    "auto_generator",
]


class LifecycleOrchestrator:
    """Manages system boot sequence, readiness checks, and reverse rollback on failure."""

    def __init__(self) -> None:
        self.adapters: Dict[str, CascadeSystemAdapter] = {}
        self.started_components: List[str] = []

    def register_adapter(self, adapter: CascadeSystemAdapter) -> None:
        self.adapters[adapter.name] = adapter

    async def boot_all(self, timeout_per_component: float = 5.0) -> Dict[str, Any]:
        self.started_components.clear()
        deployment_results: Dict[str, Any] = {}

        for name in BOOT_DEPENDENCY_ORDER:
            if name not in self.adapters:
                continue

            adapter = self.adapters[name]
            logger.info(f"🔧 Booting component '{name}' ({adapter.component_class})...")

            try:
                await asyncio.wait_for(adapter.initialize(), timeout=timeout_per_component)

                health = await asyncio.wait_for(adapter.health_check(), timeout=timeout_per_component)
                if health.get("status") != "healthy":
                    raise RuntimeError(f"Health check failed for '{name}': {health.get('reason', 'unhealthy')}")

                self.started_components.append(name)
                deployment_results[name] = {
                    "status": "deployed",
                    "health": health,
                    "component_class": adapter.component_class,
                }
                logger.info(f"   ✅ '{name}' booted successfully.")

            except Exception as e:
                err_msg = f"Boot failed for '{name}': {e}"
                logger.error(f"   ❌ {err_msg}")
                deployment_results[name] = {"status": "failed", "error": str(e)}

                logger.warning("⚠️ Triggering reverse rollback due to boot failure...")
                rollback_failures = await self.rollback_started_components()
                if rollback_failures:
                    deployment_results["_rollback_failures"] = rollback_failures

                raise RuntimeError(err_msg) from e

        return deployment_results

    async def rollback_started_components(self, timeout_per_stop: float = 5.0) -> List[Tuple[str, str]]:
        failures: List[Tuple[str, str]] = []

        for name in reversed(self.started_components):
            if name in self.adapters:
                logger.info(f"   🛑 Stopping component '{name}' in reverse order...")
                try:
                    await asyncio.wait_for(self.adapters[name].shutdown(), timeout=timeout_per_stop)
                    logger.info(f"      Stopped '{name}'.")
                except Exception as stop_err:
                    logger.error(f"   ❌ Failed to stop component '{name}': {stop_err}")
                    failures.append((name, str(stop_err)))

        self.started_components.clear()
        return failures
