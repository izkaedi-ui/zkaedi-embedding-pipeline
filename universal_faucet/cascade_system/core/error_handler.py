#!/usr/bin/env python3
"""
Universal Faucet - Cascade Error Handling System
================================================

Intelligent cascade error handling with safe rollback, context propagation,
and graceful degradation patterns. Prevents cascade failures and provides
observable error recovery.
"""

import sys
import time
import logging
import traceback
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from contextlib import contextmanager

# Add current directory to path for imports
sys.path.append('.')

from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig
from src.faucet_controller import FaucetController, NetworkConfig


class CascadeErrorLevel(Enum):
    """Error severity levels for cascade handling."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class CascadeErrorType(Enum):
    """Types of cascade errors."""
    VALIDATION = "validation"
    NETWORK = "network"
    DATABASE = "database"
    AUTHENTICATION = "authentication"
    RATE_LIMIT = "rate_limit"
    SYSTEM = "system"
    DEPENDENCY = "dependency"


@dataclass
class CascadeContext:
    """Context information for cascade error handling."""
    request_id: str
    user_id: Optional[str] = None
    wallet_address: Optional[str] = None
    network: Optional[str] = None
    operation: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    depth: int = 0
    max_depth: int = 5
    context_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CascadeError:
    """Enhanced error with cascade context."""
    message: str
    error_type: CascadeErrorType
    level: CascadeErrorLevel
    original_exception: Optional[Exception] = None
    context: CascadeContext = None
    cascade_chain: List[str] = field(default_factory=list)
    recovery_attempted: bool = False
    rollback_completed: bool = False


class CascadeErrorHandler:
    """Intelligent cascade error handling with safe rollback and recovery."""
    
    def __init__(self, max_cascade_depth: int = 5, enable_circuit_breaker: bool = True):
        self.max_cascade_depth = max_cascade_depth
        self.enable_circuit_breaker = enable_circuit_breaker
        self.cascade_history: List[CascadeError] = []
        self.circuit_breaker_state: Dict[str, Dict[str, Any]] = {}
        self.fallback_chain: List[Callable] = []
        self.rollback_actions: List[Callable] = []
        
        # Initialize logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger("cascade_error_handler")
        
        # Initialize rank-logic for intelligent error handling
        rank_config = RankConfig()
        self.rank_logic = RankLogicCorrelatedAlgorithm(rank_config)
    
    def cascade_handle_error(self, operation: Callable, context: CascadeContext, 
                           fallback: Optional[Callable] = None) -> Any:
        """Execute operation with cascade error handling."""
        try:
            self.logger.info(f"Cascade operation started: {context.operation}")
            result = operation()
            self.logger.info(f"Cascade operation completed successfully")
            return result
            
        except Exception as e:
            return self._initiate_cascade_recovery(e, context, fallback)
    
    def _initiate_cascade_recovery(self, error: Exception, context: CascadeContext, 
                                 fallback: Optional[Callable]) -> Any:
        """Initiate cascade error recovery with context enrichment."""
        cascade_error = CascadeError(
            message=str(error),
            error_type=self._classify_error(error),
            level=self._determine_error_level(error),
            original_exception=error,
            context=context,
            cascade_chain=[f"initial_error:{type(error).__name__}"]
        )
        
        self.logger.warning(f"Cascading error recovery initiated: {cascade_error.message}")
        
        # Enrich context with error information
        context.context_data.update({
            "error_type": cascade_error.error_type.value,
            "error_level": cascade_error.level.value,
            "error_message": cascade_error.message
        })
        
        # Check circuit breaker
        if self._is_circuit_breaker_triggered(context):
            return self._handle_circuit_breaker_failure(cascade_error)
        
        # Attempt cascade fallback
        if fallback:
            return self._execute_cascade_fallback(cascade_error, fallback)
        
        # Execute rollback if available
        if self.rollback_actions:
            return self._execute_safe_cascade_rollback(cascade_error)
        
        # Graceful degradation
        return self._cascade_degrade_gracefully(cascade_error)
    
    def _classify_error(self, error: Exception) -> CascadeErrorType:
        """Classify error type for appropriate handling."""
        error_str = str(error).lower()
        
        if any(word in error_str for word in ["validation", "invalid", "format"]):
            return CascadeErrorType.VALIDATION
        elif any(word in error_str for word in ["network", "connection", "timeout"]):
            return CascadeErrorType.NETWORK
        elif any(word in error_str for word in ["database", "sql", "query"]):
            return CascadeErrorType.DATABASE
        elif any(word in error_str for word in ["auth", "token", "signature"]):
            return CascadeErrorType.AUTHENTICATION
        elif any(word in error_str for word in ["rate", "limit", "throttle"]):
            return CascadeErrorType.RATE_LIMIT
        elif any(word in error_str for word in ["dependency", "import", "module"]):
            return CascadeErrorType.DEPENDENCY
        else:
            return CascadeErrorType.SYSTEM
    
    def _determine_error_level(self, error: Exception) -> CascadeErrorLevel:
        """Determine error severity level."""
        error_str = str(error).lower()
        
        if any(word in error_str for word in ["critical", "fatal", "panic"]):
            return CascadeErrorLevel.CRITICAL
        elif any(word in error_str for word in ["error", "failed", "exception"]):
            return CascadeErrorLevel.ERROR
        elif any(word in error_str for word in ["warning", "deprecated"]):
            return CascadeErrorLevel.WARNING
        else:
            return CascadeErrorLevel.INFO
    
    def _is_circuit_breaker_triggered(self, context: CascadeContext) -> bool:
        """Check if circuit breaker should be triggered."""
        if not self.enable_circuit_breaker:
            return False
        
        key = f"{context.operation}_{context.network}"
        if key not in self.circuit_breaker_state:
            self.circuit_breaker_state[key] = {
                "failure_count": 0,
                "last_failure": 0,
                "state": "closed"
            }
        
        state = self.circuit_breaker_state[key]
        current_time = time.time()
        
        # Reset if enough time has passed
        if current_time - state["last_failure"] > 60:  # 1 minute
            state["failure_count"] = 0
            state["state"] = "closed"
        
        state["failure_count"] += 1
        state["last_failure"] = current_time
        
        # Trigger circuit breaker if too many failures
        if state["failure_count"] >= 3:
            state["state"] = "open"
            self.logger.error(f"Circuit breaker triggered for {key}")
            return True
        
        return False
    
    def _handle_circuit_breaker_failure(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Handle circuit breaker failure with graceful degradation."""
        self.logger.warning("Cascade guard triggered—stopping further propagation")
        
        return {
            "success": False,
            "error": "Service temporarily unavailable due to repeated failures",
            "error_type": "circuit_breaker",
            "retry_after": 60,
            "cascade_context": cascade_error.context.context_data
        }
    
    def _execute_cascade_fallback(self, cascade_error: CascadeError, 
                                fallback: Callable) -> Any:
        """Execute cascade fallback with context propagation."""
        try:
            self.logger.info("Cascade fallback engaged: switching to degraded mode")
            cascade_error.recovery_attempted = True
            cascade_error.cascade_chain.append("fallback_engaged")
            
            # Enrich context for fallback
            cascade_error.context.context_data["fallback_mode"] = True
            cascade_error.context.context_data["original_error"] = cascade_error.message
            
            result = fallback()
            self.logger.info("Cascade fallback completed successfully")
            return result
            
        except Exception as fallback_error:
            cascade_error.cascade_chain.append(f"fallback_failed:{type(fallback_error).__name__}")
            self.logger.error(f"Fallback cascade failed: {fallback_error}")
            return self._execute_safe_cascade_rollback(cascade_error)
    
    def _execute_safe_cascade_rollback(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Execute safe cascade rollback in reverse order."""
        self.logger.warning("Safe cascade rollback initiated")
        
        rollback_results = []
        rollback_success = True
        
        for i, rollback_action in enumerate(reversed(self.rollback_actions)):
            try:
                result = rollback_action()
                rollback_results.append({
                    "action": f"rollback_{i}",
                    "success": True,
                    "result": result
                })
                cascade_error.cascade_chain.append(f"rollback_success_{i}")
                
            except Exception as rollback_error:
                rollback_success = False
                rollback_results.append({
                    "action": f"rollback_{i}",
                    "success": False,
                    "error": str(rollback_error)
                })
                cascade_error.cascade_chain.append(f"rollback_failed_{i}:{rollback_error}")
                self.logger.error(f"Rollback action {i} failed: {rollback_error}")
        
        cascade_error.rollback_completed = True
        
        if rollback_success:
            self.logger.info("Safe cascade rollback completed successfully")
        else:
            self.logger.error("Cascade rollback completed with errors")
        
        return {
            "success": False,
            "error": "Operation failed and rollback completed",
            "rollback_results": rollback_results,
            "cascade_context": cascade_error.context.context_data,
            "cascade_chain": cascade_error.cascade_chain
        }
    
    def _cascade_degrade_gracefully(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Implement graceful degradation when no fallback is available."""
        self.logger.info("Cascade graceful degradation initiated")
        
        # Determine degradation level based on error type
        degradation_level = self._determine_degradation_level(cascade_error.error_type)
        
        # Apply degradation strategies
        degraded_response = self._apply_degradation_strategy(cascade_error, degradation_level)
        
        cascade_error.cascade_chain.append(f"degradation_applied:{degradation_level}")
        
        return degraded_response
    
    def _determine_degradation_level(self, error_type: CascadeErrorType) -> str:
        """Determine appropriate degradation level."""
        degradation_map = {
            CascadeErrorType.VALIDATION: "minimal",
            CascadeErrorType.NETWORK: "offline",
            CascadeErrorType.DATABASE: "cached",
            CascadeErrorType.AUTHENTICATION: "anonymous",
            CascadeErrorType.RATE_LIMIT: "throttled",
            CascadeErrorType.SYSTEM: "basic",
            CascadeErrorType.DEPENDENCY: "fallback"
        }
        return degradation_map.get(error_type, "basic")
    
    def _apply_degradation_strategy(self, cascade_error: CascadeError, 
                                  degradation_level: str) -> Dict[str, Any]:
        """Apply specific degradation strategy."""
        strategies = {
            "minimal": self._minimal_degradation,
            "offline": self._offline_degradation,
            "cached": self._cached_degradation,
            "anonymous": self._anonymous_degradation,
            "throttled": self._throttled_degradation,
            "basic": self._basic_degradation,
            "fallback": self._fallback_degradation
        }
        
        strategy = strategies.get(degradation_level, self._basic_degradation)
        return strategy(cascade_error)
    
    def _minimal_degradation(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Minimal degradation for validation errors."""
        return {
            "success": False,
            "error": "Invalid request format",
            "error_type": "validation",
            "suggestion": "Please check your input format",
            "cascade_context": cascade_error.context.context_data
        }
    
    def _offline_degradation(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Offline degradation for network errors."""
        return {
            "success": False,
            "error": "Service temporarily offline",
            "error_type": "network",
            "retry_after": 30,
            "offline_mode": True,
            "cascade_context": cascade_error.context.context_data
        }
    
    def _cached_degradation(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Cached degradation for database errors."""
        return {
            "success": True,
            "data": "cached_data",
            "warning": "Using cached data due to database issues",
            "cascade_context": cascade_error.context.context_data
        }
    
    def _anonymous_degradation(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Anonymous degradation for authentication errors."""
        return {
            "success": True,
            "data": "public_data",
            "warning": "Anonymous access due to authentication issues",
            "cascade_context": cascade_error.context.context_data
        }
    
    def _throttled_degradation(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Throttled degradation for rate limit errors."""
        return {
            "success": False,
            "error": "Rate limit exceeded",
            "error_type": "rate_limit",
            "retry_after": 60,
            "cascade_context": cascade_error.context.context_data
        }
    
    def _basic_degradation(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Basic degradation for system errors."""
        return {
            "success": False,
            "error": "Service temporarily unavailable",
            "error_type": "system",
            "retry_after": 30,
            "cascade_context": cascade_error.context.context_data
        }
    
    def _fallback_degradation(self, cascade_error: CascadeError) -> Dict[str, Any]:
        """Fallback degradation for dependency errors."""
        return {
            "success": True,
            "data": "fallback_data",
            "warning": "Using fallback data due to dependency issues",
            "cascade_context": cascade_error.context.context_data
        }
    
    def add_fallback(self, fallback_func: Callable):
        """Add a fallback function to the cascade chain."""
        self.fallback_chain.append(fallback_func)
        self.logger.info(f"Added fallback function: {fallback_func.__name__}")
    
    def add_rollback_action(self, rollback_func: Callable):
        """Add a rollback action to the cascade chain."""
        self.rollback_actions.append(rollback_func)
        self.logger.info(f"Added rollback action: {rollback_func.__name__}")
    
    def prevent_cascade_failure(self, context: CascadeContext) -> bool:
        """Prevent cascade failure by checking conditions."""
        if context.depth >= context.max_depth:
            self.logger.warning("Cascade depth limit reached—stopping propagation")
            return False
        
        # Check for circuit breaker state
        if self._is_circuit_breaker_triggered(context):
            return False
        
        return True
    
    def stop_error_cascade(self, cascade_error: CascadeError, reason: str):
        """Explicitly stop error cascade propagation."""
        self.logger.warning(f"Error cascade suppressed: {reason}")
        cascade_error.cascade_chain.append(f"cascade_stopped:{reason}")
        
        # Log the cascade context for observability
        self.logger.info(f"Context-enriched cascade error: {cascade_error.cascade_chain}")
    
    def get_cascade_metrics(self) -> Dict[str, Any]:
        """Get cascade error handling metrics."""
        total_errors = len(self.cascade_history)
        error_types = {}
        recovery_success = 0
        rollback_success = 0
        
        for error in self.cascade_history:
            error_type = error.error_type.value
            error_types[error_type] = error_types.get(error_type, 0) + 1
            
            if error.recovery_attempted:
                recovery_success += 1
            if error.rollback_completed:
                rollback_success += 1
        
        return {
            "total_errors": total_errors,
            "error_types": error_types,
            "recovery_success_rate": recovery_success / total_errors if total_errors > 0 else 0,
            "rollback_success_rate": rollback_success / total_errors if total_errors > 0 else 0,
            "circuit_breaker_states": len(self.circuit_breaker_state)
        }


@contextmanager
def cascade_error_context(handler: CascadeErrorHandler, context: CascadeContext):
    """Context manager for cascade error handling."""
    try:
        yield handler
    except Exception as e:
        handler._initiate_cascade_recovery(e, context, None)
    finally:
        # Cleanup if needed
        pass


def cascade_retry_policy(max_retries: int = 3, backoff_factor: float = 2.0):
    """Decorator for cascade retry policy."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        wait_time = backoff_factor ** attempt
                        time.sleep(wait_time)
            
            # If all retries failed, raise the last exception
            raise last_exception
        
        return wrapper
    return decorator


def cascade_guard(handler: CascadeErrorHandler, context: CascadeContext):
    """Decorator for cascade guard pattern."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            if not handler.prevent_cascade_failure(context):
                return handler._handle_circuit_breaker_failure(
                    CascadeError("Cascade guard triggered", CascadeErrorType.SYSTEM, CascadeErrorLevel.WARNING, context=context)
                )
            
            context.depth += 1
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


# Example usage functions
def example_cascade_operation():
    """Example operation that might fail."""
    # Simulate a failure
    raise ValueError("Example cascade error")


def example_fallback_operation():
    """Example fallback operation."""
    return {"data": "fallback_data", "source": "cascade_fallback"}


def example_rollback_action():
    """Example rollback action."""
    return {"action": "rollback_completed", "timestamp": time.time()}


def main():
    """Example usage of cascade error handling."""
    # Create cascade error handler
    handler = CascadeErrorHandler(max_cascade_depth=5, enable_circuit_breaker=True)
    
    # Add fallback and rollback actions
    handler.add_fallback(example_fallback_operation)
    handler.add_rollback_action(example_rollback_action)
    
    # Create context
    context = CascadeContext(
        request_id="req_123",
        user_id="user_456",
        wallet_address="0x742d35Cc6634C0532925a3b8D4C9db96C4b4d8b6",
        network="sepolia",
        operation="claim_tokens"
    )
    
    # Execute with cascade error handling
    result = handler.cascade_handle_error(
        operation=example_cascade_operation,
        context=context,
        fallback=example_fallback_operation
    )
    
    print("Cascade error handling result:", result)
    print("Cascade metrics:", handler.get_cascade_metrics())


if __name__ == "__main__":
    main() 