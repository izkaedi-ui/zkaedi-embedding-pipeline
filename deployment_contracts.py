from __future__ import annotations

import os
import inspect
import asyncio
import logging
from typing import Dict, Any, Protocol, Optional, Callable

logger = logging.getLogger("deployment_contracts")


class DeployableSystem(Protocol):
    async def initialize(self) -> None:
        ...

    async def health_check(self) -> Dict[str, Any]:
        ...

    async def shutdown(self) -> None:
        ...


class CascadeSystemAdapter:
    """Adapter wrapping cascade system instances to enforce DeployableSystem lifecycle contracts,
    thread-isolated execution timeouts, health-check evidence, and component provenance.
    """

    def __init__(
        self,
        name: str,
        instance: Any,
        component_class: str,
        is_fake: bool = False,
        declared_module_version: str = "1.0.0",
        declared_build_id: str = "build-2026-v2",
        timeout_seconds: float = 5.0,
    ) -> None:
        self.name = name
        self.instance = instance
        self.component_class = component_class
        self.is_fake = is_fake
        self.declared_module_version = declared_module_version
        self.declared_build_id = declared_build_id
        self.timeout_seconds = timeout_seconds
        self._initialized = False

    @property
    def system_name(self) -> str:
        return self.name

    async def _invoke_with_timeout(self, method_name: str, *args: Any) -> Any:
        method = getattr(self.instance, method_name, None)
        if not callable(method):
            raise TypeError(f"Component '{self.component_class}' does not implement mandatory lifecycle method '{method_name}()'")

        if inspect.iscoroutinefunction(method):
            return await asyncio.wait_for(method(*args), timeout=self.timeout_seconds)
        else:
            return await asyncio.wait_for(asyncio.to_thread(method, *args), timeout=self.timeout_seconds)

    async def initialize(self) -> None:
        await self._invoke_with_timeout("initialize")
        self._initialized = True
        logger.info(f"System '{self.name}' ({self.component_class}) initialized successfully. [is_fake={self.is_fake}]")

    async def health_check(self) -> Dict[str, Any]:
        if not self._initialized:
            return {
                "status": "unhealthy",
                "reason": "not_initialized",
                "component_class": self.component_class,
                "is_fake": self.is_fake,
            }

        try:
            res = await self._invoke_with_timeout("health_check")
            if isinstance(res, dict):
                fresh_copy = dict(res)
                fresh_copy.update({
                    "component_class": self.component_class,
                    "declared_module_version": self.declared_module_version,
                    "declared_build_id": self.declared_build_id,
                    "is_fake": self.is_fake,
                })
                return fresh_copy

            return {
                "status": "healthy" if res else "unhealthy",
                "system": self.name,
                "initialized": True,
                "component_class": self.component_class,
                "declared_module_version": self.declared_module_version,
                "declared_build_id": self.declared_build_id,
                "is_fake": self.is_fake,
            }
        except asyncio.TimeoutError:
            return {
                "status": "unhealthy",
                "reason": f"health_check_timeout_exceeded_{self.timeout_seconds}s",
                "component_class": self.component_class,
                "is_fake": self.is_fake,
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "reason": str(e),
                "component_class": self.component_class,
                "is_fake": self.is_fake,
            }

    async def shutdown(self) -> None:
        try:
            await self._invoke_with_timeout("shutdown")
        except Exception as e:
            logger.error(f"Error during shutdown of system '{self.name}': {e}")
            raise
        finally:
            self._initialized = False
        logger.info(f"System '{self.name}' shut down successfully.")


def create_system_adapter(
    name: str,
    cls_or_factory: Any,
    is_fake: bool = False,
    *args: Any,
    **kwargs: Any,
) -> CascadeSystemAdapter:
    env = os.getenv("ENVIRONMENT", "development").lower()

    if env == "production" and is_fake:
        raise RuntimeError(f"CRITICAL PRODUCTION DEPLOYMENT FAILURE: Fake/Mock component for '{name}' is strictly prohibited when ENVIRONMENT=production!")

    try:
        instance = cls_or_factory(*args, **kwargs)
        comp_class = getattr(cls_or_factory, "__name__", str(cls_or_factory))
    except Exception as e:
        logger.error(f"Failed to instantiate system '{name}': {e}")
        raise RuntimeError(f"Constructor failed for system '{name}': {e}") from e

    for required_method in ("initialize", "health_check", "shutdown"):
        if not callable(getattr(instance, required_method, None)):
            raise TypeError(f"Class '{comp_class}' does not implement mandatory lifecycle method '{required_method}()'")

    return CascadeSystemAdapter(name, instance, component_class=comp_class, is_fake=is_fake)
