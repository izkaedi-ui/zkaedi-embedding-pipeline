#!/usr/bin/env python3
"""
Universal Faucet - Cascade Circuit Breaker System
=================================================

Advanced cascade circuit breaker with adaptive thresholds, cascading fallbacks,
recovery coordination, bulkheads, hedging, and comprehensive observability.
"""

import sys
import time
import random
import asyncio
import logging
from typing import Dict, List, Any, Optional, Callable, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
from contextlib import asynccontextmanager

# Add current directory to path for imports
sys.path.append('.')

from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig
from src.faucet_controller import FaucetController, NetworkConfig


class BreakerState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"
    ISOLATED = "isolated"


class CascadeEvent(Enum):
    """Cascade event types for observability."""
    CASCADE_STARTED = "cascade.started"
    BREAKER_OPENED = "breaker.opened"
    BREAKER_CLOSED = "breaker.closed"
    FALLBACK_TIER_ENGAGED = "fallback.tier.engaged"
    PROBE_ATTEMPTED = "probe.attempted"
    REVERSE_CASCADE = "reverse.cascade"
    CASCADE_EXHAUSTED = "cascade.exhausted"
    EARLY_CASCADE = "early.cascade"
    SHORT_CIRCUITED = "short_circuited"


@dataclass
class CascadeContext:
    """Context for cascade circuit breaker operations."""
    request_id: str
    operation: str
    timestamp: float = field(default_factory=time.time)
    cascade_id: str = field(default_factory=lambda: f"cascade_{int(time.time() * 1000)}")
    trace_chain: List[str] = field(default_factory=list)
    breaker_state: BreakerState = BreakerState.CLOSED
    tier_history: List[Tuple[str, str]] = field(default_factory=list)
    latency_history: List[float] = field(default_factory=list)
    error_history: List[str] = field(default_factory=list)
    recovery_attempted: bool = False
    max_depth: int = 5
    current_depth: int = 0


@dataclass
class CascadeResult:
    """Result of a cascade circuit breaker operation."""
    success: bool
    data: Optional[Any] = None
    tier: str = "primary"
    breaker_state: BreakerState = BreakerState.CLOSED
    latency: float = 0.0
    error: Optional[str] = None
    context: CascadeContext = None
    trace_chain: List[str] = field(default_factory=list)
    cascade_events: List[str] = field(default_factory=list)


class AdaptiveCircuitBreaker:
    """Adaptive circuit breaker with dynamic thresholds and health scoring."""
    
    def __init__(self, 
                 window_size: int = 60,
                 failure_threshold: float = 0.2,
                 min_calls: int = 50,
                 reset_timeout: int = 5,
                 name: str = "default"):
        self.window_size = window_size
        self.failure_threshold = failure_threshold
        self.min_calls = min_calls
        self.reset_timeout = reset_timeout
        self.name = name
        self.state = BreakerState.CLOSED
        self.last_state_change = time.time()
        self.history: List[Tuple[float, bool, float]] = []
        self.probe_in_progress = False
        self.health_score = 1.0
        self.adaptive_threshold = failure_threshold
        
        # Initialize logging
        self.logger = logging.getLogger(f"adaptive_circuit_breaker_{name}")
        
        # Initialize rank-logic for health scoring
        rank_config = RankConfig()
        self.rank_logic = RankLogicCorrelatedAlgorithm(rank_config)
    
    def _prune_history(self):
        """Prune old history entries."""
        cutoff = time.time() - self.window_size
        self.history = [h for h in self.history if h[0] >= cutoff]
    
    def record(self, success: bool, latency: float):
        """Record operation result and update breaker state."""
        self._prune_history()
        self.history.append((time.time(), success, latency))
        self._evaluate_state()
        
        # Update health score
        self._update_health_score()
    
    def _evaluate_state(self):
        """Evaluate and update circuit breaker state."""
        if self.state == BreakerState.OPEN:
            if time.time() - self.last_state_change >= self.reset_timeout:
                self._transition_to_half_open()
            return
        
        total = len(self.history)
        if total < self.min_calls:
            return  # Not enough data
        
        failures = sum(1 for _, success, _ in self.history if not success)
        failure_rate = failures / total
        avg_latency = sum(lat for _, _, lat in self.history) / total if self.history else 0
        
        # Adaptive threshold based on latency and health score
        self.adaptive_threshold = self._calculate_adaptive_threshold(avg_latency)
        
        if failure_rate >= self.adaptive_threshold:
            self._trip()
        elif self.state == BreakerState.HALF_OPEN and failure_rate < self.adaptive_threshold / 2:
            self._close()
    
    def _calculate_adaptive_threshold(self, avg_latency: float) -> float:
        """Calculate adaptive threshold based on latency and health score."""
        base_threshold = self.failure_threshold
        
        # Adjust based on latency spikes
        if avg_latency > 1.5 * (sum(lat for _, _, lat in self.history) / len(self.history) if self.history else 0):
            base_threshold *= 0.8  # More conservative
        
        # Adjust based on health score
        health_factor = max(0.5, min(1.5, self.health_score))
        base_threshold *= health_factor
        
        return base_threshold
    
    def _update_health_score(self):
        """Update health score based on recent performance."""
        if not self.history:
            return
        
        recent_history = self.history[-10:]  # Last 10 operations
        success_rate = sum(1 for _, success, _ in recent_history if success) / len(recent_history)
        avg_latency = sum(lat for _, _, lat in recent_history) / len(recent_history)
        
        # Calculate health score (0.0 to 1.0)
        latency_score = max(0.0, 1.0 - (avg_latency / 5.0))  # Normalize latency
        self.health_score = (success_rate * 0.7) + (latency_score * 0.3)
    
    def _trip(self):
        """Trip the circuit breaker."""
        if self.state != BreakerState.OPEN:
            self.state = BreakerState.OPEN
            self.last_state_change = time.time()
            self.logger.warning(f"Circuit breaker {self.name} opened")
            self._emit_event(CascadeEvent.BREAKER_OPENED, {
                "reason": "adaptive_threshold_exceeded",
                "failure_threshold": self.adaptive_threshold,
                "health_score": self.health_score
            })
    
    def _close(self):
        """Close the circuit breaker."""
        self.state = BreakerState.CLOSED
        self.last_state_change = time.time()
        self.logger.info(f"Circuit breaker {self.name} closed")
        self._emit_event(CascadeEvent.BREAKER_CLOSED, {
            "health_score": self.health_score
        })
    
    def _transition_to_half_open(self):
        """Transition to half-open state."""
        self.state = BreakerState.HALF_OPEN
        self.last_state_change = time.time()
        self.logger.info(f"Circuit breaker {self.name} half-open")
    
    def allow(self) -> bool:
        """Check if circuit breaker allows operations."""
        if self.state == BreakerState.OPEN:
            return False
        elif self.state == BreakerState.HALF_OPEN:
            if not self.probe_in_progress:
                self.probe_in_progress = True
                return True
            return False
        return True
    
    def probe_complete(self, success: bool, latency: float):
        """Complete a probe operation."""
        self.probe_in_progress = False
        self.record(success, latency)
    
    def should_early_cascade(self) -> bool:
        """Determine if early cascade should be triggered."""
        # Early cascade if health score is low or in half-open state
        if self.health_score < 0.3:
            return True
        if self.state == BreakerState.HALF_OPEN:
            return random.random() < 0.3
        return False
    
    def _emit_event(self, event: CascadeEvent, context: Dict[str, Any]):
        """Emit cascade event for observability."""
        event_data = {
            "event": event.value,
            "breaker_name": self.name,
            "state": self.state.value,
            "health_score": self.health_score,
            "timestamp": time.time(),
            **context
        }
        self.logger.info(f"Cascade event: {event_data}")


class CascadeCircuitBreaker:
    """Main cascade circuit breaker orchestrator."""
    
    def __init__(self, 
                 max_cascade_depth: int = 5,
                 enable_hedging: bool = True,
                 enable_bulkheads: bool = True):
        self.max_cascade_depth = max_cascade_depth
        self.enable_hedging = enable_hedging
        self.enable_bulkheads = enable_bulkheads
        self.breakers: Dict[str, AdaptiveCircuitBreaker] = {}
        self.cascade_history: List[CascadeResult] = []
        self.bulkheads: Dict[str, Dict[str, Any]] = {}
        
        # Initialize logging
        self.logger = logging.getLogger("cascade_circuit_breaker")
        
        # Initialize rank-logic for intelligent decisions
        rank_config = RankConfig()
        self.rank_logic = RankLogicCorrelatedAlgorithm(rank_config)
    
    def get_or_create_breaker(self, name: str, **kwargs) -> AdaptiveCircuitBreaker:
        """Get or create a circuit breaker for a specific operation."""
        if name not in self.breakers:
            self.breakers[name] = AdaptiveCircuitBreaker(name=name, **kwargs)
        return self.breakers[name]
    
    async def cascade_with_breaker(self,
                                 primary_operation: Callable,
                                 fallback_operations: List[Callable],
                                 breaker_name: str,
                                 input_data: Any,
                                 context: CascadeContext) -> CascadeResult:
        """Execute operation with cascade circuit breaker protection."""
        try:
            self.logger.info(f"Cascade circuit breaker initiated: {context.operation}")
            context.trace_chain.append("cascade_started")
            
            # Get or create breaker
            breaker = self.get_or_create_breaker(breaker_name)
            context.breaker_state = breaker.state
            
            # Check for early cascade
            if breaker.should_early_cascade():
                context.trace_chain.append("early_cascade_triggered")
                self._emit_event(CascadeEvent.EARLY_CASCADE, context, {"reason": "health_score_low"})
                return await self._apply_fallbacks(fallback_operations, input_data, context, "early_cascade")
            
            # Check if breaker allows operation
            if not breaker.allow():
                context.trace_chain.append("short_circuited_by_breaker")
                self._emit_event(CascadeEvent.SHORT_CIRCUITED, context, {"reason": "breaker_open"})
                return await self._apply_fallbacks(fallback_operations, input_data, context, "breaker_open")
            
            # Execute primary operation
            start_time = time.time()
            try:
                result = await primary_operation(input_data)
                latency = time.time() - start_time
                
                # Record success
                if breaker.state == BreakerState.HALF_OPEN:
                    breaker.probe_complete(success=True, latency=latency)
                else:
                    breaker.record(success=True, latency=latency)
                
                context.latency_history.append(latency)
                context.trace_chain.append("primary_success")
                
                return CascadeResult(
                    success=True,
                    data=result,
                    tier="primary",
                    breaker_state=breaker.state,
                    latency=latency,
                    context=context,
                    trace_chain=context.trace_chain.copy()
                )
                
            except Exception as e:
                latency = time.time() - start_time
                
                # Record failure
                if breaker.state == BreakerState.HALF_OPEN:
                    breaker.probe_complete(success=False, latency=latency)
                else:
                    breaker.record(success=False, latency=latency)
                
                context.latency_history.append(latency)
                context.error_history.append(str(e))
                context.trace_chain.append(f"primary_failed:{type(e).__name__}")
                
                self._emit_event(CascadeEvent.CASCADE_STARTED, context, {"reason": "primary_failure"})
                return await self._apply_fallbacks(fallback_operations, input_data, context, "primary_failure")
                
        except Exception as e:
            self.logger.error(f"Cascade circuit breaker error: {e}")
            return CascadeResult(
                success=False,
                tier="error",
                error=str(e),
                context=context,
                trace_chain=context.trace_chain.copy()
            )
    
    async def _apply_fallbacks(self,
                              fallback_operations: List[Callable],
                              input_data: Any,
                              context: CascadeContext,
                              cascade_reason: str) -> CascadeResult:
        """Apply fallback operations with circuit breaker protection."""
        context.trace_chain.append(f"fallback_cascade_started:{cascade_reason}")
        
        for level, fallback_operation in enumerate(fallback_operations, start=1):
            tier_name = f"fallback_{level}"
            
            # Check cascade depth limit
            if context.current_depth >= context.max_depth:
                context.trace_chain.append("cascade_depth_limit_reached")
                break
            
            try:
                self._emit_event(CascadeEvent.FALLBACK_TIER_ENGAGED, context, {
                    "tier": tier_name,
                    "level": level
                })
                
                # Execute fallback with optional hedging
                if self.enable_hedging and level == 1:
                    result = await self._execute_with_hedging(fallback_operation, input_data, context)
                else:
                    result = await fallback_operation(input_data)
                
                context.tier_history.append((tier_name, "success"))
                context.trace_chain.append(f"{tier_name}_success")
                
                return CascadeResult(
                    success=True,
                    data=result,
                    tier=tier_name,
                    breaker_state=context.breaker_state,
                    latency=0.0,  # Could track individual fallback latency
                    context=context,
                    trace_chain=context.trace_chain.copy()
                )
                
            except Exception as e:
                context.tier_history.append((tier_name, f"failed:{str(e)}"))
                context.trace_chain.append(f"{tier_name}_failed:{type(e).__name__}")
                context.current_depth += 1
                
                # Continue to next fallback
                await asyncio.sleep(min(0.1 * level, 1))  # Adaptive delay
        
        # All fallbacks exhausted
        context.trace_chain.append("cascade_exhausted")
        self._emit_event(CascadeEvent.CASCADE_EXHAUSTED, context, {})
        
        return CascadeResult(
            success=False,
            tier="degraded",
            error="All fallback tiers exhausted",
            context=context,
            trace_chain=context.trace_chain.copy()
        )
    
    async def _execute_with_hedging(self, fallback_operation: Callable, input_data: Any, context: CascadeContext):
        """Execute fallback with hedging for low-latency critical calls."""
        # For critical operations, issue hedged request after short delay
        if self.enable_hedging:
            # Simulate hedging by adding small delay
            await asyncio.sleep(0.05)
        
        return await fallback_operation(input_data)
    
    async def reverse_cascade_recovery(self, context: CascadeContext) -> bool:
        """Attempt reverse cascade recovery when primary becomes healthy."""
        try:
            self.logger.info("Reverse cascade recovery initiated")
            context.trace_chain.append("reverse_cascade_started")
            context.recovery_attempted = True
            
            # Check if primary is healthy
            primary_breaker = self.get_or_create_breaker("primary")
            if primary_breaker.state == BreakerState.CLOSED and primary_breaker.health_score > 0.7:
                context.trace_chain.append("reverse_cascade_successful")
                self._emit_event(CascadeEvent.REVERSE_CASCADE, context, {"status": "successful"})
                return True
            else:
                context.trace_chain.append("reverse_cascade_failed")
                self._emit_event(CascadeEvent.REVERSE_CASCADE, context, {"status": "failed"})
                return False
                
        except Exception as e:
            context.trace_chain.append(f"reverse_cascade_error:{str(e)}")
            self.logger.error(f"Reverse cascade recovery error: {e}")
            return False
    
    def create_bulkhead(self, name: str, max_concurrent: int = 10):
        """Create a bulkhead for resource isolation."""
        if self.enable_bulkheads:
            self.bulkheads[name] = {
                "max_concurrent": max_concurrent,
                "current": 0,
                "semaphore": asyncio.Semaphore(max_concurrent)
            }
            self.logger.info(f"Created bulkhead: {name} with max_concurrent={max_concurrent}")
    
    @asynccontextmanager
    async def bulkhead_context(self, name: str):
        """Context manager for bulkhead resource management."""
        if name in self.bulkheads and self.enable_bulkheads:
            bulkhead = self.bulkheads[name]
            async with bulkhead["semaphore"]:
                bulkhead["current"] += 1
                try:
                    yield
                finally:
                    bulkhead["current"] -= 1
        else:
            yield
    
    def _emit_event(self, event: CascadeEvent, context: CascadeContext, additional_context: Dict[str, Any]):
        """Emit cascade event for observability."""
        event_data = {
            "event": event.value,
            "cascade_id": context.cascade_id,
            "request_id": context.request_id,
            "operation": context.operation,
            "breaker_state": context.breaker_state.value,
            "timestamp": time.time(),
            "trace_chain": context.trace_chain,
            **additional_context
        }
        self.logger.info(f"Cascade event: {event_data}")
    
    def get_cascade_metrics(self) -> Dict[str, Any]:
        """Get comprehensive cascade circuit breaker metrics."""
        metrics = {
            "total_operations": len(self.cascade_history),
            "breaker_states": {name: breaker.state.value for name, breaker in self.breakers.items()},
            "health_scores": {name: breaker.health_score for name, breaker in self.breakers.items()},
            "bulkhead_usage": {
                name: {
                    "current": bulkhead["current"],
                    "max_concurrent": bulkhead["max_concurrent"]
                } for name, bulkhead in self.bulkheads.items()
            }
        }
        
        # Calculate success rates by tier
        success_by_tier = {}
        for result in self.cascade_history:
            tier = result.tier
            success_by_tier[tier] = success_by_tier.get(tier, 0) + (1 if result.success else 0)
        
        metrics["success_by_tier"] = success_by_tier
        
        return metrics


# Example usage functions
async def primary_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Primary claim operation that might fail."""
    wallet = input_data.get("wallet", "")
    network = input_data.get("network", "")
    
    # Simulate primary operation
    if not wallet.startswith("0x"):
        raise ValueError("Invalid wallet format")
    
    # Simulate network delay
    await asyncio.sleep(0.1)
    
    return {"success": True, "amount": "0.01 ETH", "source": "primary"}


async def secondary_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Secondary claim operation."""
    await asyncio.sleep(0.05)
    return {"success": True, "amount": "0.005 ETH", "source": "secondary"}


async def tertiary_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Tertiary claim operation."""
    await asyncio.sleep(0.03)
    return {"success": True, "amount": "0.001 ETH", "source": "tertiary"}


async def emergency_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Emergency claim operation."""
    await asyncio.sleep(0.01)
    return {"success": True, "amount": "0.0001 ETH", "source": "emergency"}


async def degraded_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Degraded claim operation."""
    return {
        "success": False,
        "error": "Service degraded",
        "source": "degraded",
        "message": "Using cached data due to system issues"
    }


async def main():
    """Example usage of cascade circuit breaker system."""
    # Create cascade circuit breaker
    cascade_breaker = CascadeCircuitBreaker(
        max_cascade_depth=5,
        enable_hedging=True,
        enable_bulkheads=True
    )
    
    # Create bulkheads
    cascade_breaker.create_bulkhead("claim_operations", max_concurrent=5)
    cascade_breaker.create_bulkhead("fallback_operations", max_concurrent=3)
    
    # Create context
    context = CascadeContext(
        request_id=str(int(time.time() * 1000)),
        operation="claim_tokens",
        context_data={"wallet": "invalid_wallet", "network": "sepolia"}
    )
    
    # Execute with cascade circuit breaker
    result = await cascade_breaker.cascade_with_breaker(
        primary_operation=primary_claim_operation,
        fallback_operations=[
            secondary_claim_operation,
            tertiary_claim_operation,
            emergency_claim_operation,
            degraded_claim_operation
        ],
        breaker_name="claim_breaker",
        input_data={"wallet": "invalid_wallet", "network": "sepolia"},
        context=context
    )
    
    print("Cascade circuit breaker result:", result)
    print("Trace chain:", result.trace_chain)
    print("Cascade metrics:", cascade_breaker.get_cascade_metrics())


if __name__ == "__main__":
    asyncio.run(main()) 