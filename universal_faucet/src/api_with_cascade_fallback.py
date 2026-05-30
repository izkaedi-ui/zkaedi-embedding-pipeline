#!/usr/bin/env python3
"""
Universal Faucet - Enhanced API with Cascading Fallback
=======================================================

FastAPI application with intelligent cascading fallback system,
tiered fallbacks, and graceful degradation patterns.
"""

import sys
import time
import uuid
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Add current directory to path for imports
sys.path.append('.')

from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig
from src.faucet_controller import FaucetController, NetworkConfig
from cascade_fallback_system import (
    CascadingFallbackSystem, FallbackContext, FallbackTier, 
    cascade_fallback_decorator, safe_cascade_degrade, controlled_fallback_cascade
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
    fallback_tier: Optional[str] = None
    fallback_chain: Optional[List[str]] = None


class HealthResponse(BaseModel):
    overall: str
    components: Dict[str, str]
    fallback_metrics: Optional[Dict[str, Any]] = None


# Initialize FastAPI app
app = FastAPI(
    title="Universal Faucet API with Cascading Fallback",
    description="Intelligent faucet with cascading fallback system",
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

# Initialize cascading fallback system
fallback_system = CascadingFallbackSystem(max_fallback_depth=5, enable_guards=True)


# Fallback operations for different tiers
def primary_claim_operation(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """Primary claim operation with full validation."""
    wallet = request_data["wallet"]
    network = request_data["network"]
    signature = request_data["signature"]
    message = request_data["message"]
    
    # Full validation and claim execution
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
    claim_result = execute_claim(wallet, network)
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


def secondary_claim_operation(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """Secondary claim operation with reduced validation."""
    wallet = request_data["wallet"]
    network = request_data["network"]
    
    # Reduced validation for secondary tier
    if not wallet.startswith("0x"):
        raise ValueError("Invalid wallet format")
    
    # Execute claim with reduced validation
    claim_result = execute_claim(wallet, network)
    if not claim_result.get("success", False):
        raise ValueError("Claim execution failed")
    
    return {
        "success": True,
        "amount": "0.005 ETH",
        "source": "secondary",
        "transaction_hash": claim_result.get("data", {}).get("transaction_hash"),
        "warning": "Reduced validation applied"
    }


def tertiary_claim_operation(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """Tertiary claim operation with minimal validation."""
    wallet = request_data["wallet"]
    network = request_data["network"]
    
    # Minimal validation for tertiary tier
    if len(wallet) < 10:
        raise ValueError("Wallet too short")
    
    # Execute claim with minimal validation
    claim_result = execute_claim(wallet, network)
    if not claim_result.get("success", False):
        raise ValueError("Claim execution failed")
    
    return {
        "success": True,
        "amount": "0.001 ETH",
        "source": "tertiary",
        "transaction_hash": claim_result.get("data", {}).get("transaction_hash"),
        "warning": "Minimal validation applied"
    }


def emergency_claim_operation(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """Emergency claim operation with emergency procedures."""
    wallet = request_data["wallet"]
    network = request_data["network"]
    
    # Emergency procedures - no validation
    claim_result = execute_claim(wallet, network)
    if not claim_result.get("success", False):
        raise ValueError("Emergency claim failed")
    
    return {
        "success": True,
        "amount": "0.0001 ETH",
        "source": "emergency",
        "transaction_hash": claim_result.get("data", {}).get("transaction_hash"),
        "warning": "Emergency mode - no validation"
    }


def degraded_claim_operation(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """Degraded claim operation - return cached/fallback data."""
    wallet = request_data["wallet"]
    network = request_data["network"]
    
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


def execute_claim(wallet: str, network: str) -> Dict[str, Any]:
    """Execute a token claim."""
    try:
        # Simulate claim execution
        time.sleep(0.1)
        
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


# API Endpoints with cascading fallback
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint with fallback metrics."""
    try:
        # Check rank-logic health
        rank_logic_stats = rank_logic.get_system_stats()
        
        # Check controller health
        controller_health = faucet_controller.health_check()
        
        # Get fallback metrics
        fallback_metrics = fallback_system.get_fallback_metrics()
        
        overall_health = "healthy"
        if controller_health.get("overall") != "healthy":
            overall_health = "degraded"
        
        return HealthResponse(
            overall=overall_health,
            components={
                "rank_logic": "healthy" if rank_logic_stats else "degraded",
                "faucet_controller": controller_health.get("overall", "unknown"),
                "fallback_system": "healthy"
            },
            fallback_metrics=fallback_metrics
        )
        
    except Exception as e:
        return HealthResponse(
            overall="degraded",
            components={
                "rank_logic": "unknown",
                "faucet_controller": "unknown",
                "fallback_system": "unknown"
            },
            fallback_metrics={"error": str(e)}
        )


@app.post("/claim", response_model=ClaimResponse)
async def claim_tokens(request: ClaimRequest):
    """Claim tokens with cascading fallback system."""
    try:
        # Create fallback context
        context = FallbackContext(
            request_id=str(uuid.uuid4()),
            operation="claim_tokens",
            context_data={
                "wallet": request.wallet,
                "network": request.network,
                "signature_length": len(request.signature),
                "message": request.message
            }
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
                fallback_tier=result.tier.value,
                fallback_chain=result.fallback_chain
            )
        else:
            return ClaimResponse(
                success=False,
                message="Claim failed",
                error=result.error,
                fallback_tier=result.tier.value,
                fallback_chain=result.fallback_chain
            )
            
    except Exception as e:
        return ClaimResponse(
            success=False,
            message="Claim processing error",
            error=str(e),
            fallback_tier="error",
            fallback_chain=["system_error"]
        )


@app.post("/claim/batch", response_model=List[ClaimResponse])
async def batch_claim_tokens(requests: List[ClaimRequest]):
    """Batch claim tokens with cascading fallback."""
    try:
        results = []
        
        for i, request in enumerate(requests):
            # Create context for each request
            context = FallbackContext(
                request_id=str(uuid.uuid4()),
                operation=f"batch_claim_{i}",
                context_data={
                    "batch_index": i,
                    "wallet": request.wallet,
                    "network": request.network
                }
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
                    fallback_tier=result.tier.value,
                    fallback_chain=result.fallback_chain
                ))
            else:
                results.append(ClaimResponse(
                    success=False,
                    message="Claim failed",
                    error=result.error,
                    fallback_tier=result.tier.value,
                    fallback_chain=result.fallback_chain
                ))
        
        return results
        
    except Exception as e:
        return [ClaimResponse(
            success=False,
            message="Batch claim processing error",
            error=str(e),
            fallback_tier="error",
            fallback_chain=["batch_system_error"]
        )]


@app.get("/fallback/status")
async def get_fallback_status():
    """Get cascading fallback system status."""
    try:
        metrics = fallback_system.get_fallback_metrics()
        
        return {
            "status": "healthy",
            "metrics": metrics,
            "active_guards": len(fallback_system.fallback_guards),
            "tiered_fallbacks": {
                tier.value: len(operations) 
                for tier, operations in fallback_system.tiered_fallbacks.items()
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


@app.post("/fallback/recovery")
async def trigger_fallback_recovery():
    """Trigger reverse cascade recovery."""
    try:
        # Create a dummy context for recovery
        context = FallbackContext(
            request_id=str(uuid.uuid4()),
            operation="fallback_recovery"
        )
        
        # Attempt reverse cascade recovery
        recovery_success = fallback_system.reverse_cascade_recovery(context)
        
        return {
            "success": recovery_success,
            "message": "Reverse cascade recovery completed",
            "recovery_successful": recovery_success,
            "fallback_chain": context.fallback_chain
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.post("/fallback/guard/{operation}/{tier}")
async def set_fallback_guard(operation: str, tier: str, blocked: bool = True):
    """Set a fallback guard for specific operation and tier."""
    try:
        fallback_tier = FallbackTier(tier)
        fallback_system.set_fallback_guard(operation, fallback_tier, blocked)
        
        return {
            "success": True,
            "message": f"Fallback guard set for {operation}_{tier}",
            "blocked": blocked
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.get("/fallback/metrics")
async def get_fallback_metrics():
    """Get detailed fallback metrics."""
    try:
        metrics = fallback_system.get_fallback_metrics()
        
        # Calculate success rates
        total_operations = metrics.get("total_operations", 0)
        success_by_tier = metrics.get("success_by_tier", {})
        failure_by_tier = metrics.get("failure_by_tier", {})
        
        success_rates = {}
        for tier in ["primary", "secondary", "tertiary", "emergency", "degraded"]:
            successes = success_by_tier.get(tier, 0)
            failures = failure_by_tier.get(tier, 0)
            total = successes + failures
            if total > 0:
                success_rates[tier] = successes / total
            else:
                success_rates[tier] = 0.0
        
        return {
            "metrics": metrics,
            "success_rates": success_rates,
            "recovery_attempts": metrics.get("recovery_attempts", 0),
            "active_guards": metrics.get("active_guards", 0)
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


# Decorator example for cascading fallback
@cascade_fallback_decorator([
    secondary_claim_operation,
    tertiary_claim_operation,
    emergency_claim_operation
], max_depth=4)
def decorated_claim_operation(wallet: str, network: str) -> Dict[str, Any]:
    """Example of decorated function with cascading fallback."""
    return primary_claim_operation({"wallet": wallet, "network": network})


# Safe cascade degradation example
degradation_strategies = {
    "cached": lambda wallet, network: {"success": True, "data": "cached_data"},
    "fallback": lambda wallet, network: {"success": True, "data": "fallback_data"},
    "emergency": lambda wallet, network: {"success": True, "data": "emergency_data"}
}

@safe_cascade_degrade(primary_claim_operation, degradation_strategies)
def safe_claim_operation(wallet: str, network: str) -> Dict[str, Any]:
    """Example of safe cascade degradation."""
    return primary_claim_operation({"wallet": wallet, "network": network})


# Controlled fallback cascade example
fallback_chain = [
    secondary_claim_operation,
    tertiary_claim_operation,
    emergency_claim_operation
]

guard_conditions = [
    lambda wallet, network: len(wallet) < 10,  # Skip if wallet too short
    lambda wallet, network: network == "testnet",  # Skip for testnet
    lambda wallet, network: False  # Always try emergency
]

@controlled_fallback_cascade(fallback_chain, guard_conditions)
def controlled_claim_operation(wallet: str, network: str) -> Dict[str, Any]:
    """Example of controlled fallback cascade."""
    return primary_claim_operation({"wallet": wallet, "network": network})


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000) 