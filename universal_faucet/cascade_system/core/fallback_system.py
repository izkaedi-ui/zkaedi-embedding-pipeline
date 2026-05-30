#!/usr/bin/env python3
"""
Universal Faucet - Cascading Fallback System
============================================

Intelligent cascading fallback with tiered fallbacks, guards, context enrichment,
and reverse cascade recovery. Provides safe, controlled fallback escalation.
"""

import sys
import time
import logging
import uuid
from typing import Dict, List, Any, Optional, Callable, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
from contextlib import contextmanager

# Add current directory to path for imports
sys.path.append('.')

from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig
from src.faucet_controller import FaucetController, NetworkConfig


class FallbackTier(Enum):
    """Fallback tiers for cascading fallback system."""
    PRIMARY = "primary"
    SECONDARY = "secondary"
    TERTIARY = "tertiary"
    EMERGENCY = "emergency"
    DEGRADED = "degraded"


class FallbackStatus(Enum):
    """Status of fallback operations."""
    SUCCESS = "success"
    FAILED = "failed"
    GUARDED = "guarded"
    RECOVERED = "recovered"


@dataclass
class FallbackContext:
    """Context for cascading fallback operations."""
    request_id: str
    operation: str
    timestamp: float = field(default_factory=time.time)
    tier_history: List[Tuple[FallbackTier, str]] = field(default_factory=list)
    fallback_chain: List[str] = field(default_factory=list)
    recovery_attempted: bool = False
    max_depth: int = 5
    current_depth: int = 0


@dataclass
class FallbackResult:
    """Result of a fallback operation."""
    success: bool
    data: Optional[Any] = None
    tier: FallbackTier = FallbackTier.PRIMARY
    status: FallbackStatus = FallbackStatus.SUCCESS
    error: Optional[str] = None
    context: FallbackContext = None
    fallback_chain: List[str] = field(default_factory=list)


class CascadingFallbackSystem:
    """Intelligent cascading fallback system with tiered fallbacks and guards."""
    
    def __init__(self, max_fallback_depth: int = 5, enable_guards: bool = True):
        self.max_fallback_depth = max_fallback_depth
        self.enable_guards = enable_guards
        self.fallback_history: List[FallbackResult] = []
        self.fallback_guards: Dict[str, Dict[str, Any]] = {}
        self.tiered_fallbacks: Dict[FallbackTier, List[Callable]] = {
            FallbackTier.PRIMARY: [],
            FallbackTier.SECONDARY: [],
            FallbackTier.TERTIARY: [],
            FallbackTier.EMERGENCY: [],
            FallbackTier.DEGRADED: []
        }
        
        # Initialize logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger("cascade_fallback_system")
        
        # Initialize rank-logic for intelligent fallback decisions
        rank_config = RankConfig()
        self.rank_logic = RankLogicCorrelatedAlgorithm(rank_config)
    
    def cascade_fallback(self, primary_operation: Callable, fallback_operations: List[Callable], 
                        input_data: Any, context: FallbackContext) -> FallbackResult:
        """Execute cascading fallback with tiered fallbacks and guards."""
        try:
            self.logger.info(f"Cascading fallback initiated for operation: {context.operation}")
            
            # Try primary operation
            result = self._execute_primary_operation(primary_operation, input_data, context)
            if result.success:
                self.logger.info("Primary operation succeeded - no fallback needed")
                return result
            
            # Primary failed - initiate fallback cascade
            self.logger.warning("Primary failed; initiating fallback cascade")
            return self._execute_fallback_cascade(fallback_operations, input_data, context)
            
        except Exception as e:
            self.logger.error(f"Cascade fallback system error: {e}")
            return self._create_emergency_result(context, str(e))
    
    def _execute_primary_operation(self, primary_operation: Callable, input_data: Any, 
                                 context: FallbackContext) -> FallbackResult:
        """Execute primary operation with context enrichment."""
        try:
            context.tier_history.append((FallbackTier.PRIMARY, "attempted"))
            context.fallback_chain.append("primary_attempted")
            
            result = primary_operation(input_data)
            
            context.tier_history.append((FallbackTier.PRIMARY, "success"))
            context.fallback_chain.append("primary_success")
            
            return FallbackResult(
                success=True,
                data=result,
                tier=FallbackTier.PRIMARY,
                status=FallbackStatus.SUCCESS,
                context=context,
                fallback_chain=context.fallback_chain.copy()
            )
            
        except Exception as e:
            context.tier_history.append((FallbackTier.PRIMARY, f"failed:{str(e)}"))
            context.fallback_chain.append(f"primary_failed:{type(e).__name__}")
            
            return FallbackResult(
                success=False,
                tier=FallbackTier.PRIMARY,
                status=FallbackStatus.FAILED,
                error=str(e),
                context=context,
                fallback_chain=context.fallback_chain.copy()
            )
    
    def _execute_fallback_cascade(self, fallback_operations: List[Callable], input_data: Any,
                                context: FallbackContext) -> FallbackResult:
        """Execute cascading fallback with tiered escalation."""
        fallback_tiers = [
            (FallbackTier.SECONDARY, "secondary"),
            (FallbackTier.TERTIARY, "tertiary"),
            (FallbackTier.EMERGENCY, "emergency"),
            (FallbackTier.DEGRADED, "degraded")
        ]
        
        for i, (tier, tier_name) in enumerate(fallback_tiers):
            if i >= len(fallback_operations):
                break
            
            # Check fallback cascade guard
            if self._is_fallback_cascade_guarded(context, tier):
                self.logger.warning(f"Fallback cascade halted by guard at {tier_name} tier")
                context.fallback_chain.append(f"cascade_guarded_at_{tier_name}")
                return self._create_guarded_result(context, tier)
            
            # Execute fallback tier
            result = self._execute_fallback_tier(
                fallback_operations[i], input_data, context, tier, tier_name
            )
            
            if result.success:
                self.logger.info(f"Fallback tier {tier_name} activated via cascade after tier {i} failure")
                return result
            
            # Fallback tier failed - continue to next tier
            context.current_depth += 1
        
        # All fallbacks exhausted
        self.logger.error("Cascade fallback exhausted - all tiers failed")
        return self._create_exhausted_result(context)
    
    def _execute_fallback_tier(self, fallback_operation: Callable, input_data: Any,
                             context: FallbackContext, tier: FallbackTier, tier_name: str) -> FallbackResult:
        """Execute a specific fallback tier with context enrichment."""
        try:
            self.logger.info(f"Fallback cascade: trying tier {tier_name}")
            context.tier_history.append((tier, "attempted"))
            context.fallback_chain.append(f"{tier_name}_attempted")
            
            # Enrich context for fallback
            context.context_data = context.context_data or {}
            context.context_data.update({
                "fallback_tier": tier_name,
                "fallback_depth": context.current_depth,
                "timestamp": time.time()
            })
            
            result = fallback_operation(input_data)
            
            context.tier_history.append((tier, "success"))
            context.fallback_chain.append(f"{tier_name}_success")
            
            return FallbackResult(
                success=True,
                data=result,
                tier=tier,
                status=FallbackStatus.SUCCESS,
                context=context,
                fallback_chain=context.fallback_chain.copy()
            )
            
        except Exception as e:
            context.tier_history.append((tier, f"failed:{str(e)}"))
            context.fallback_chain.append(f"{tier_name}_failed:{type(e).__name__}")
            
            self.logger.warning(f"Fallback tier {tier_name} failed: {e}")
            
            return FallbackResult(
                success=False,
                tier=tier,
                status=FallbackStatus.FAILED,
                error=str(e),
                context=context,
                fallback_chain=context.fallback_chain.copy()
            )
    
    def _is_fallback_cascade_guarded(self, context: FallbackContext, tier: FallbackTier) -> bool:
        """Check if fallback cascade should be guarded."""
        if not self.enable_guards:
            return False
        
        # Check depth limit
        if context.current_depth >= context.max_depth:
            self.logger.warning(f"Fallback cascade depth limit reached: {context.current_depth}")
            return True
        
        # Check tier-specific guards
        guard_key = f"{context.operation}_{tier.value}"
        if guard_key in self.fallback_guards:
            guard_state = self.fallback_guards[guard_key]
            if guard_state.get("blocked", False):
                self.logger.warning(f"Fallback cascade guard triggered for {guard_key}")
                return True
        
        return False
    
    def add_tiered_fallback(self, tier: FallbackTier, fallback_operation: Callable):
        """Add a fallback operation to a specific tier."""
        self.tiered_fallbacks[tier].append(fallback_operation)
        self.logger.info(f"Added fallback operation to tier {tier.value}")
    
    def set_fallback_guard(self, operation: str, tier: FallbackTier, blocked: bool = True):
        """Set a fallback guard for specific operation and tier."""
        guard_key = f"{operation}_{tier.value}"
        self.fallback_guards[guard_key] = {
            "blocked": blocked,
            "timestamp": time.time(),
            "reason": "manual_guard_set"
        }
        self.logger.info(f"Set fallback guard for {guard_key}: blocked={blocked}")
    
    def reverse_cascade_recovery(self, context: FallbackContext) -> bool:
        """Attempt reverse cascade recovery to restore primary path."""
        try:
            self.logger.info("Rollback of fallback cascade: restoring primary path")
            context.recovery_attempted = True
            context.fallback_chain.append("recovery_attempted")
            
            # Check if primary is healthy again
            if self._is_primary_healthy(context):
                context.fallback_chain.append("recovery_successful")
                self.logger.info("Reverse cascade recovery successful")
                return True
            else:
                context.fallback_chain.append("recovery_failed")
                self.logger.warning("Reverse cascade recovery failed - primary still unhealthy")
                return False
                
        except Exception as e:
            context.fallback_chain.append(f"recovery_error:{str(e)}")
            self.logger.error(f"Reverse cascade recovery error: {e}")
            return False
    
    def _is_primary_healthy(self, context: FallbackContext) -> bool:
        """Check if primary operation is healthy again."""
        # Use rank-logic to determine health
        try:
            health_score = self.rank_logic.get_system_stats().get("health_score", 0.0)
            return health_score > 0.7  # 70% health threshold
        except:
            return False
    
    def _create_guarded_result(self, context: FallbackContext, tier: FallbackTier) -> FallbackResult:
        """Create result when fallback cascade is guarded."""
        return FallbackResult(
            success=False,
            tier=tier,
            status=FallbackStatus.GUARDED,
            error="Fallback cascade halted by guard",
            context=context,
            fallback_chain=context.fallback_chain.copy()
        )
    
    def _create_exhausted_result(self, context: FallbackContext) -> FallbackResult:
        """Create result when all fallbacks are exhausted."""
        return FallbackResult(
            success=False,
            tier=FallbackTier.DEGRADED,
            status=FallbackStatus.FAILED,
            error="All fallback tiers exhausted",
            context=context,
            fallback_chain=context.fallback_chain.copy()
        )
    
    def _create_emergency_result(self, context: FallbackContext, error: str) -> FallbackResult:
        """Create emergency result for system errors."""
        return FallbackResult(
            success=False,
            tier=FallbackTier.EMERGENCY,
            status=FallbackStatus.FAILED,
            error=f"Emergency fallback: {error}",
            context=context,
            fallback_chain=context.fallback_chain.copy()
        )
    
    def get_fallback_metrics(self) -> Dict[str, Any]:
        """Get cascading fallback metrics."""
        total_operations = len(self.fallback_history)
        success_by_tier = {}
        failure_by_tier = {}
        recovery_attempts = 0
        
        for result in self.fallback_history:
            tier = result.tier.value
            if result.success:
                success_by_tier[tier] = success_by_tier.get(tier, 0) + 1
            else:
                failure_by_tier[tier] = failure_by_tier.get(tier, 0) + 1
            
            if result.context and result.context.recovery_attempted:
                recovery_attempts += 1
        
        return {
            "total_operations": total_operations,
            "success_by_tier": success_by_tier,
            "failure_by_tier": failure_by_tier,
            "recovery_attempts": recovery_attempts,
            "active_guards": len(self.fallback_guards)
        }


def cascade_fallback_decorator(fallback_operations: List[Callable], max_depth: int = 5):
    """Decorator for cascading fallback operations."""
    def decorator(primary_operation: Callable):
        def wrapper(*args, **kwargs):
            # Create fallback system
            fallback_system = CascadingFallbackSystem(max_fallback_depth=max_depth)
            
            # Create context
            context = FallbackContext(
                request_id=str(uuid.uuid4()),
                operation=primary_operation.__name__,
                context_data={
                    "args": str(args),
                    "kwargs": str(kwargs)
                }
            )
            
            # Execute with cascading fallback
            result = fallback_system.cascade_fallback(
                primary_operation=lambda: primary_operation(*args, **kwargs),
                fallback_operations=fallback_operations,
                input_data={"args": args, "kwargs": kwargs},
                context=context
            )
            
            return result.data if result.success else None
        
        return wrapper
    return decorator


def safe_cascade_degrade(primary_operation: Callable, degradation_strategies: Dict[str, Callable]):
    """Safe cascade degradation with multiple strategies."""
    def wrapper(*args, **kwargs):
        try:
            return primary_operation(*args, **kwargs)
        except Exception as e:
            # Try degradation strategies in order
            for strategy_name, strategy_func in degradation_strategies.items():
                try:
                    return strategy_func(*args, **kwargs)
                except Exception as strategy_error:
                    continue
            
            # All strategies failed
            raise e
    
    return wrapper


def controlled_fallback_cascade(fallback_chain: List[Callable], guard_conditions: List[Callable] = None):
    """Controlled fallback cascade with guard conditions."""
    def wrapper(*args, **kwargs):
        for i, fallback_func in enumerate(fallback_chain):
            # Check guard conditions
            if guard_conditions and i < len(guard_conditions):
                guard_func = guard_conditions[i]
                if guard_func(*args, **kwargs):
                    continue  # Skip this fallback
            
            try:
                return fallback_func(*args, **kwargs)
            except Exception as e:
                continue
        
        # All fallbacks failed
        raise Exception("All fallback operations failed")
    
    return wrapper


# Example usage functions
def primary_claim_operation(wallet: str, network: str) -> Dict[str, Any]:
    """Primary claim operation that might fail."""
    # Simulate primary operation
    if wallet.startswith("0x"):
        return {"success": True, "amount": "0.01 ETH", "source": "primary"}
    else:
        raise ValueError("Invalid wallet format")


def secondary_claim_operation(wallet: str, network: str) -> Dict[str, Any]:
    """Secondary claim operation."""
    return {"success": True, "amount": "0.005 ETH", "source": "secondary"}


def tertiary_claim_operation(wallet: str, network: str) -> Dict[str, Any]:
    """Tertiary claim operation."""
    return {"success": True, "amount": "0.001 ETH", "source": "tertiary"}


def emergency_claim_operation(wallet: str, network: str) -> Dict[str, Any]:
    """Emergency claim operation."""
    return {"success": True, "amount": "0.0001 ETH", "source": "emergency"}


def degraded_claim_operation(wallet: str, network: str) -> Dict[str, Any]:
    """Degraded claim operation."""
    return {"success": False, "error": "Service degraded", "source": "degraded"}


def main():
    """Example usage of cascading fallback system."""
    # Create fallback system
    fallback_system = CascadingFallbackSystem(max_fallback_depth=5, enable_guards=True)
    
    # Add tiered fallbacks
    fallback_system.add_tiered_fallback(FallbackTier.SECONDARY, secondary_claim_operation)
    fallback_system.add_tiered_fallback(FallbackTier.TERTIARY, tertiary_claim_operation)
    fallback_system.add_tiered_fallback(FallbackTier.EMERGENCY, emergency_claim_operation)
    fallback_system.add_tiered_fallback(FallbackTier.DEGRADED, degraded_claim_operation)
    
    # Create context
    context = FallbackContext(
        request_id=str(uuid.uuid4()),
        operation="claim_tokens",
        context_data={"wallet": "invalid_wallet", "network": "sepolia"}
    )
    
    # Execute with cascading fallback
    result = fallback_system.cascade_fallback(
        primary_operation=primary_claim_operation,
        fallback_operations=[
            secondary_claim_operation,
            tertiary_claim_operation,
            emergency_claim_operation,
            degraded_claim_operation
        ],
        input_data={"wallet": "invalid_wallet", "network": "sepolia"},
        context=context
    )
    
    print("Cascade fallback result:", result)
    print("Fallback chain:", result.fallback_chain)
    print("Fallback metrics:", fallback_system.get_fallback_metrics())


if __name__ == "__main__":
    main()

# Compatibility alias
CascadeFallbackSystem = CascadingFallbackSystem 