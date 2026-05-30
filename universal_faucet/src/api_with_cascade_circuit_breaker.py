#!/usr/bin/env python3
"""
Universal Faucet - Enhanced API with Cascade Circuit Breaker
===========================================================

FastAPI application with advanced cascade circuit breaker integration,
adaptive thresholds, hedging, bulkheads, and comprehensive observability.
"""

import sys
import time
import uuid
import asyncio
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Add current directory to path for imports
sys.path.append('.')

from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig
from src.faucet_controller import FaucetController, NetworkConfig
from cascade_circuit_breaker import (
    CascadeCircuitBreaker, CascadeContext, CascadeEvent, BreakerState
)


# Pydantic models
class ClaimRequest(BaseModel):
    wallet: str = Field(..., description="Wallet address")
    network: str = Field(..., description="Network name")
    signature: str = Field(..., description="Signature")
    message: str = Field(..., description="Message")


class ClaimResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    tier: Optional[str] = None
    breaker_state: Optional[str] = None
    latency: Optional[float] = None
    trace_chain: Optional[List[str]] = None


class HealthResponse(BaseModel):
    overall: str
    components: Dict[str, str]
    breaker_metrics: Optional[Dict[str, Any]] = None


# Initialize FastAPI app
app = FastAPI(
    title="Universal Faucet API with Cascade Circuit Breaker",
    description="Intelligent faucet with cascade circuit breaker protection",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
rank_config = RankConfig()
rank_logic = RankLogicCorrelatedAlgorithm(rank_config)

networks = {
    "sepolia": NetworkConfig(
        rpc_url="https://sepolia.infura.io/v3/YOUR_PROJECT_ID",
        chain_id=11155111,
        gas_price="auto",
        amount_per_claim="0.01 ETH",
        contract_address="",
        private_key=""
    ),
    "goerli": NetworkConfig(
        rpc_url="https://goerli.infura.io/v3/YOUR_PROJECT_ID",
        chain_id=5,
        gas_price="auto",
        amount_per_claim="0.01 ETH",
        contract_address="",
        private_key=""
    )
}

faucet_controller = FaucetController(networks, rank_config)

# Initialize cascade circuit breaker
cascade_breaker = CascadeCircuitBreaker(
    max_cascade_depth=5,
    enable_hedging=True,
    enable_bulkheads=True
)

# Create bulkheads for resource isolation
cascade_breaker.create_bulkhead("claim_operations", max_concurrent=10)
cascade_breaker.create_bulkhead("fallback_operations", max_concurrent=5)
cascade_breaker.create_bulkhead("validation_operations", max_concurrent=3)


# Circuit breaker protected operations
async def primary_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Primary claim operation with full validation and circuit breaker protection."""
    wallet = input_data["wallet"]
    network = input_data["network"]
    signature = input_data["signature"]
    message = input_data["message"]
    
    # Full validation
    if not wallet.startswith("0x"):
        raise ValueError("Invalid wallet format")
    
    # Verify signature
    signature_valid = faucet_controller.verify_signature(wallet, message, signature)
    if not signature_valid.get("valid", False):
        raise ValueError("Invalid signature")
    
    # Check eligibility
    should_allow, reason, rank = rank_logic.should_allow_claim(wallet)
    if not should_allow:
        raise ValueError(f"Claim not allowed: {reason}")
    
    # Execute claim
    claim_result = await execute_claim(wallet, network)
    if not claim_result.get("success", False):
        raise ValueError("Claim execution failed")
    
    # Record feedback
    rank_logic.record_feedback(wallet, True, 0.8, rank)
    
    return {
        "success": True,
        "amount": "0.01 ETH",
        "source": "primary",
        "transaction_hash": claim_result.get("data", {}).get("transaction_hash"),
        "rank": rank
    }


async def secondary_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Secondary claim operation with reduced validation."""
    wallet = input_data["wallet"]
    network = input_data["network"]
    
    # Reduced validation for secondary tier
    if not wallet.startswith("0x"):
        raise ValueError("Invalid wallet format")
    
    # Execute claim with reduced validation
    claim_result = await execute_claim(wallet, network)
    if not claim_result.get("success", False):
        raise ValueError("Claim execution failed")
    
    return {
        "success": True,
        "amount": "0.005 ETH",
        "source": "secondary",
        "transaction_hash": claim_result.get("data", {}).get("transaction_hash"),
        "warning": "Reduced validation applied"
    }


async def tertiary_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Tertiary claim operation with minimal validation."""
    wallet = input_data["wallet"]
    network = input_data["network"]
    
    # Minimal validation for tertiary tier
    if len(wallet) < 10:
        raise ValueError("Wallet too short")
    
    # Execute claim with minimal validation
    claim_result = await execute_claim(wallet, network)
    if not claim_result.get("success", False):
        raise ValueError("Claim execution failed")
    
    return {
        "success": True,
        "amount": "0.001 ETH",
        "source": "tertiary",
        "transaction_hash": claim_result.get("data", {}).get("transaction_hash"),
        "warning": "Minimal validation applied"
    }


async def emergency_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Emergency claim operation with emergency procedures."""
    wallet = input_data["wallet"]
    network = input_data["network"]
    
    # Emergency procedures - no validation
    claim_result = await execute_claim(wallet, network)
    if not claim_result.get("success", False):
        raise ValueError("Emergency claim failed")
    
    return {
        "success": True,
        "amount": "0.0001 ETH",
        "source": "emergency",
        "transaction_hash": claim_result.get("data", {}).get("transaction_hash"),
        "warning": "Emergency mode - no validation"
    }


async def degraded_claim_operation(input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Degraded claim operation - return cached/fallback data."""
    wallet = input_data["wallet"]
    network = input_data["network"]
    
    # Return cached/fallback data
    return {
        "success": False,
        "error": "Service degraded",
        "source": "degraded",
        "message": "Using cached data due to system issues",
        "cached_data": {
            "wallet": wallet,
            "network": network,
            "status": "degraded"
        }
    }


async def execute_claim(wallet: str, network: str) -> Dict[str, Any]:
    """Execute a token claim with circuit breaker protection."""
    try:
        # Simulate claim execution with network delay
        await asyncio.sleep(0.1)
        
        return {
            "success": True,
            "data": {
                "wallet": wallet,
                "network": network,
                "amount": "0.01 ETH",
                "transaction_hash": f"0x{wallet[:8]}...",
                "timestamp": time.time()
            }
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


# API Endpoints with cascade circuit breaker
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint with circuit breaker metrics."""
    try:
        # Check rank-logic health
        rank_logic_stats = rank_logic.get_system_stats()
        
        # Check controller health
        controller_health = faucet_controller.health_check()
        
        # Get circuit breaker metrics
        breaker_metrics = cascade_breaker.get_cascade_metrics()
        
        overall_health = "healthy"
        if controller_health.get("overall") != "healthy":
            overall_health = "degraded"
        
        return HealthResponse(
            overall=overall_health,
            components={
                "rank_logic": "healthy" if rank_logic_stats else "degraded",
                "faucet_controller": controller_health.get("overall", "unknown"),
                "circuit_breaker": "healthy"
            },
            breaker_metrics=breaker_metrics
        )
        
    except Exception as e:
        return HealthResponse(
            overall="degraded",
            components={
                "rank_logic": "unknown",
                "faucet_controller": "unknown",
                "circuit_breaker": "unknown"
            },
            breaker_metrics={"error": str(e)}
        )


@app.post("/claim", response_model=ClaimResponse)
async def claim_tokens(request: ClaimRequest):
    """Claim tokens with cascade circuit breaker protection."""
    try:
        # Create cascade context
        context = CascadeContext(
            request_id=str(uuid.uuid4()),
            operation="claim_tokens",
            context_data={
                "wallet": request.wallet,
                "network": request.network,
                "signature_length": len(request.signature),
                "message": request.message
            }
        )
        
        # Execute with cascade circuit breaker
        async with cascade_breaker.bulkhead_context("claim_operations"):
            result = await cascade_breaker.cascade_with_breaker(
                primary_operation=primary_claim_operation,
                fallback_operations=[
                    secondary_claim_operation,
                    tertiary_claim_operation,
                    emergency_claim_operation,
                    degraded_claim_operation
                ],
                breaker_name="claim_breaker",
                input_data={
                    "wallet": request.wallet,
                    "network": request.network,
                    "signature": request.signature,
                    "message": request.message
                },
                context=context
            )
        
        if result.success:
            return ClaimResponse(
                success=True,
                message="Tokens claimed successfully",
                data=result.data,
                tier=result.tier,
                breaker_state=result.breaker_state.value,
                latency=result.latency,
                trace_chain=result.trace_chain
            )
        else:
            return ClaimResponse(
                success=False,
                message="Claim failed",
                error=result.error,
                tier=result.tier,
                breaker_state=result.breaker_state.value,
                latency=result.latency,
                trace_chain=result.trace_chain
            )
            
    except Exception as e:
        return ClaimResponse(
            success=False,
            message="Claim processing error",
            error=str(e),
            tier="error",
            breaker_state="unknown",
            trace_chain=["system_error"]
        )


@app.post("/claim/batch", response_model=List[ClaimResponse])
async def batch_claim_tokens(requests: List[ClaimRequest]):
    """Batch claim tokens with cascade circuit breaker protection."""
    try:
        results = []
        
        for i, request in enumerate(requests):
            # Create context for each request
            context = CascadeContext(
                request_id=str(uuid.uuid4()),
                operation=f"batch_claim_{i}",
                context_data={
                    "batch_index": i,
                    "wallet": request.wallet,
                    "network": request.network
                }
            )
            
            # Execute with cascade circuit breaker
            async with cascade_breaker.bulkhead_context("claim_operations"):
                result = await cascade_breaker.cascade_with_breaker(
                    primary_operation=primary_claim_operation,
                    fallback_operations=[
                        secondary_claim_operation,
                        tertiary_claim_operation,
                        emergency_claim_operation,
                        degraded_claim_operation
                    ],
                    breaker_name="claim_breaker",
                    input_data={
                        "wallet": request.wallet,
                        "network": request.network,
                        "signature": request.signature,
                        "message": request.message
                    },
                    context=context
                )
            
            if result.success:
                results.append(ClaimResponse(
                    success=True,
                    message="Tokens claimed successfully",
                    data=result.data,
                    tier=result.tier,
                    breaker_state=result.breaker_state.value,
                    latency=result.latency,
                    trace_chain=result.trace_chain
                ))
            else:
                results.append(ClaimResponse(
                    success=False,
                    message="Claim failed",
                    error=result.error,
                    tier=result.tier,
                    breaker_state=result.breaker_state.value,
                    latency=result.latency,
                    trace_chain=result.trace_chain
                ))
        
        return results
        
    except Exception as e:
        return [ClaimResponse(
            success=False,
            message="Batch claim processing error",
            error=str(e),
            tier="error",
            breaker_state="unknown",
            trace_chain=["batch_system_error"]
        )]


@app.get("/breaker/status")
async def get_breaker_status():
    """Get cascade circuit breaker system status."""
    try:
        metrics = cascade_breaker.get_cascade_metrics()
        
        return {
            "status": "healthy",
            "metrics": metrics,
            "bulkheads": {
                name: {
                    "current": bulkhead["current"],
                    "max_concurrent": bulkhead["max_concurrent"],
                    "utilization": bulkhead["current"] / bulkhead["max_concurrent"]
                } for name, bulkhead in cascade_breaker.bulkheads.items()
            },
            "breakers": {
                name: {
                    "state": breaker.state.value,
                    "health_score": breaker.health_score,
                    "adaptive_threshold": breaker.adaptive_threshold
                } for name, breaker in cascade_breaker.breakers.items()
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


@app.post("/breaker/recovery")
async def trigger_breaker_recovery():
    """Trigger reverse cascade recovery."""
    try:
        # Create a dummy context for recovery
        context = CascadeContext(
            request_id=str(uuid.uuid4()),
            operation="breaker_recovery"
        )
        
        # Attempt reverse cascade recovery
        recovery_success = await cascade_breaker.reverse_cascade_recovery(context)
        
        return {
            "success": recovery_success,
            "message": "Reverse cascade recovery completed",
            "recovery_successful": recovery_success,
            "trace_chain": context.trace_chain
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.get("/breaker/metrics")
async def get_breaker_metrics():
    """Get detailed circuit breaker metrics."""
    try:
        metrics = cascade_breaker.get_cascade_metrics()
        
        # Calculate success rates
        total_operations = metrics.get("total_operations", 0)
        success_by_tier = metrics.get("success_by_tier", {})
        
        success_rates = {}
        for tier in ["primary", "fallback_1", "fallback_2", "fallback_3", "degraded"]:
            successes = success_by_tier.get(tier, 0)
            if total_operations > 0:
                success_rates[tier] = successes / total_operations
            else:
                success_rates[tier] = 0.0
        
        return {
            "metrics": metrics,
            "success_rates": success_rates,
            "breaker_states": metrics.get("breaker_states", {}),
            "health_scores": metrics.get("health_scores", {}),
            "bulkhead_usage": metrics.get("bulkhead_usage", {})
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.post("/breaker/reset/{breaker_name}")
async def reset_breaker(breaker_name: str):
    """Reset a specific circuit breaker."""
    try:
        breaker = cascade_breaker.get_or_create_breaker(breaker_name)
        
        # Force close the breaker
        breaker.state = BreakerState.CLOSED
        breaker.last_state_change = time.time()
        breaker.health_score = 1.0
        breaker.history = []
        
        return {
            "success": True,
            "message": f"Circuit breaker {breaker_name} reset",
            "breaker_state": breaker.state.value,
            "health_score": breaker.health_score
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.get("/breaker/events")
async def get_breaker_events():
    """Get recent circuit breaker events."""
    try:
        # This would typically come from a logging/monitoring system
        # For now, return a sample of events
        events = [
            {
                "event": "cascade.started",
                "timestamp": time.time(),
                "breaker_name": "claim_breaker",
                "state": "closed"
            },
            {
                "event": "breaker.opened",
                "timestamp": time.time() - 60,
                "breaker_name": "claim_breaker",
                "state": "open",
                "reason": "adaptive_threshold_exceeded"
            }
        ]
        
        return {
            "events": events,
            "total_events": len(events)
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000) 