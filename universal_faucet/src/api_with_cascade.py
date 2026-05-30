#!/usr/bin/env python3
"""
Universal Faucet - Enhanced API with Cascade Error Handling
==========================================================

FastAPI application with intelligent cascade error handling,
graceful degradation, and comprehensive error recovery.
"""

import sys
import time
import uuid
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Add current directory to path for imports
sys.path.append('.')

from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig
from src.faucet_controller import FaucetController, NetworkConfig
from cascade_error_handler import (
    CascadeErrorHandler, CascadeContext, CascadeError, 
    cascade_error_context, cascade_retry_policy, cascade_guard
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
    cascade_context: Optional[Dict[str, Any]] = None


class HealthResponse(BaseModel):
    overall: str
    components: Dict[str, str]
    cascade_metrics: Optional[Dict[str, Any]] = None


# Initialize FastAPI app
app = FastAPI(
    title="Universal Faucet API",
    description="Intelligent faucet with cascade error handling",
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

# Initialize components with cascade error handling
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

# Initialize cascade error handler
cascade_handler = CascadeErrorHandler(max_cascade_depth=5, enable_circuit_breaker=True)


# Cascade error handling decorators
def cascade_error_wrapper(func):
    """Decorator to wrap API endpoints with cascade error handling."""
    async def wrapper(*args, **kwargs):
        request_id = str(uuid.uuid4())
        
        # Create cascade context
        context = CascadeContext(
            request_id=request_id,
            operation=func.__name__,
            context_data={
                "endpoint": func.__name__,
                "timestamp": time.time()
            }
        )
        
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            # Handle with cascade error recovery
            return cascade_handler.cascade_handle_error(
                operation=lambda: raise_exception(e),
                context=context,
                fallback=lambda: create_error_response(e, context)
            )
    
    return wrapper


def raise_exception(e: Exception):
    """Helper function to raise exception in cascade handler."""
    raise e


def create_error_response(e: Exception, context: CascadeContext) -> Dict[str, Any]:
    """Create error response for cascade fallback."""
    return {
        "success": False,
        "error": str(e),
        "error_type": "cascade_fallback",
        "request_id": context.request_id,
        "cascade_context": context.context_data
    }


# API Endpoints with cascade error handling
@app.get("/health", response_model=HealthResponse)
@cascade_error_wrapper
async def health_check():
    """Health check endpoint with cascade error handling."""
    try:
        # Check rank-logic health
        rank_logic_stats = rank_logic.get_system_stats()
        
        # Check controller health
        controller_health = faucet_controller.health_check()
        
        # Get cascade metrics
        cascade_metrics = cascade_handler.get_cascade_metrics()
        
        overall_health = "healthy"
        if controller_health.get("overall") != "healthy":
            overall_health = "degraded"
        
        return HealthResponse(
            overall=overall_health,
            components={
                "rank_logic": "healthy" if rank_logic_stats else "degraded",
                "faucet_controller": controller_health.get("overall", "unknown"),
                "cascade_handler": "healthy"
            },
            cascade_metrics=cascade_metrics
        )
        
    except Exception as e:
        # This will be caught by cascade_error_wrapper
        raise e


@app.get("/health/detailed")
@cascade_error_wrapper
async def detailed_health_check():
    """Detailed health check with cascade error handling."""
    try:
        # Comprehensive health check
        health_data = {
            "timestamp": time.time(),
            "components": {
                "rank_logic": {
                    "status": "healthy",
                    "stats": rank_logic.get_system_stats()
                },
                "faucet_controller": {
                    "status": "healthy",
                    "health": faucet_controller.health_check()
                },
                "cascade_handler": {
                    "status": "healthy",
                    "metrics": cascade_handler.get_cascade_metrics()
                }
            },
            "cascade_error_history": len(cascade_handler.cascade_history)
        }
        
        return {"health": health_data}
        
    except Exception as e:
        raise e


@app.post("/claim", response_model=ClaimResponse)
@cascade_retry_policy(max_retries=3, backoff_factor=1.5)
@cascade_error_wrapper
async def claim_tokens(request: ClaimRequest):
    """Claim tokens with cascade error handling."""
    try:
        # Validate request with cascade context
        context = CascadeContext(
            request_id=str(uuid.uuid4()),
            wallet_address=request.wallet,
            network=request.network,
            operation="claim_tokens",
            context_data={
                "wallet": request.wallet,
                "network": request.network,
                "signature_length": len(request.signature)
            }
        )
        
        # Check cascade guard
        if not cascade_handler.prevent_cascade_failure(context):
            return ClaimResponse(
                success=False,
                message="Service temporarily unavailable",
                error="circuit_breaker_triggered",
                cascade_context=context.context_data
            )
        
        # Verify signature with cascade error handling
        signature_valid = cascade_handler.cascade_handle_error(
            operation=lambda: faucet_controller.verify_signature(
                request.wallet, request.message, request.signature
            ),
            context=context,
            fallback=lambda: {"valid": False, "reason": "signature_verification_failed"}
        )
        
        if not signature_valid.get("valid", False):
            return ClaimResponse(
                success=False,
                message="Invalid signature",
                error="signature_verification_failed",
                cascade_context=context.context_data
            )
        
        # Check claim eligibility with cascade error handling
        claim_decision = cascade_handler.cascade_handle_error(
            operation=lambda: rank_logic.should_allow_claim(request.wallet),
            context=context,
            fallback=lambda: (True, "fallback_decision", 50.0)
        )
        
        should_allow, reason, rank = claim_decision
        
        if not should_allow:
            return ClaimResponse(
                success=False,
                message=f"Claim not allowed: {reason}",
                error="claim_denied",
                cascade_context=context.context_data
            )
        
        # Execute claim with cascade error handling
        claim_result = cascade_handler.cascade_handle_error(
            operation=lambda: execute_claim(request.wallet, request.network),
            context=context,
            fallback=lambda: {"success": False, "error": "claim_execution_failed"}
        )
        
        if claim_result.get("success", False):
            # Record feedback
            cascade_handler.cascade_handle_error(
                operation=lambda: rank_logic.record_feedback(
                    request.wallet, True, 0.8, rank
                ),
                context=context,
                fallback=lambda: None
            )
            
            return ClaimResponse(
                success=True,
                message="Tokens claimed successfully",
                data=claim_result.get("data", {}),
                cascade_context=context.context_data
            )
        else:
            return ClaimResponse(
                success=False,
                message="Claim execution failed",
                error=claim_result.get("error", "unknown_error"),
                cascade_context=context.context_data
            )
            
    except Exception as e:
        # This will be caught by cascade_error_wrapper
        raise e


@app.post("/claim/batch", response_model=List[ClaimResponse])
@cascade_error_wrapper
async def batch_claim_tokens(requests: List[ClaimRequest]):
    """Batch claim tokens with cascade error handling."""
    try:
        results = []
        
        for i, request in enumerate(requests):
            # Create context for each request
            context = CascadeContext(
                request_id=str(uuid.uuid4()),
                wallet_address=request.wallet,
                network=request.network,
                operation=f"batch_claim_{i}",
                context_data={
                    "batch_index": i,
                    "wallet": request.wallet,
                    "network": request.network
                }
            )
            
            # Process individual claim with cascade error handling
            result = cascade_handler.cascade_handle_error(
                operation=lambda: process_single_claim(request, context),
                context=context,
                fallback=lambda: ClaimResponse(
                    success=False,
                    message="Batch claim failed",
                    error="batch_processing_error",
                    cascade_context=context.context_data
                )
            )
            
            results.append(result)
        
        return results
        
    except Exception as e:
        raise e


def process_single_claim(request: ClaimRequest, context: CascadeContext) -> ClaimResponse:
    """Process a single claim within batch."""
    # Simplified claim processing for batch
    try:
        # Verify signature
        signature_valid = faucet_controller.verify_signature(
            request.wallet, request.message, request.signature
        )
        
        if not signature_valid:
            return ClaimResponse(
                success=False,
                message="Invalid signature",
                error="signature_verification_failed",
                cascade_context=context.context_data
            )
        
        # Check eligibility
        should_allow, reason, rank = rank_logic.should_allow_claim(request.wallet)
        
        if not should_allow:
            return ClaimResponse(
                success=False,
                message=f"Claim not allowed: {reason}",
                error="claim_denied",
                cascade_context=context.context_data
            )
        
        # Execute claim
        claim_result = execute_claim(request.wallet, request.network)
        
        if claim_result.get("success", False):
            # Record feedback
            rank_logic.record_feedback(request.wallet, True, 0.8, rank)
            
            return ClaimResponse(
                success=True,
                message="Tokens claimed successfully",
                data=claim_result.get("data", {}),
                cascade_context=context.context_data
            )
        else:
            return ClaimResponse(
                success=False,
                message="Claim execution failed",
                error=claim_result.get("error", "unknown_error"),
                cascade_context=context.context_data
            )
            
    except Exception as e:
        return ClaimResponse(
            success=False,
            message=f"Claim processing error: {str(e)}",
            error="processing_error",
            cascade_context=context.context_data
        )


def execute_claim(wallet: str, network: str) -> Dict[str, Any]:
    """Execute a token claim with cascade error handling."""
    try:
        # Simulate claim execution
        # In real implementation, this would interact with blockchain
        
        # Simulate network delay
        time.sleep(0.1)
        
        # Simulate success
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


@app.get("/status/user/{wallet}")
@cascade_error_wrapper
async def get_user_status(wallet: str):
    """Get user status with cascade error handling."""
    try:
        context = CascadeContext(
            request_id=str(uuid.uuid4()),
            wallet_address=wallet,
            operation="get_user_status",
            context_data={"wallet": wallet}
        )
        
        # Get user status with cascade error handling
        user_status = cascade_handler.cascade_handle_error(
            operation=lambda: faucet_controller.get_user_status(wallet),
            context=context,
            fallback=lambda: {
                "wallet": wallet,
                "status": "unknown",
                "fallback_mode": True
            }
        )
        
        return user_status
        
    except Exception as e:
        raise e


@app.get("/status/network/{network}")
@cascade_error_wrapper
async def get_network_status(network: str):
    """Get network status with cascade error handling."""
    try:
        context = CascadeContext(
            request_id=str(uuid.uuid4()),
            network=network,
            operation="get_network_status",
            context_data={"network": network}
        )
        
        # Get network status with cascade error handling
        network_status = cascade_handler.cascade_handle_error(
            operation=lambda: faucet_controller.get_network_status(network),
            context=context,
            fallback=lambda: {
                "network": network,
                "status": "unknown",
                "fallback_mode": True
            }
        )
        
        return network_status
        
    except Exception as e:
        raise e


@app.get("/status/system")
@cascade_error_wrapper
async def get_system_stats():
    """Get system statistics with cascade error handling."""
    try:
        context = CascadeContext(
            request_id=str(uuid.uuid4()),
            operation="get_system_stats",
            context_data={"timestamp": time.time()}
        )
        
        # Get system stats with cascade error handling
        system_stats = cascade_handler.cascade_handle_error(
            operation=lambda: {
                "rank_logic": rank_logic.get_system_stats(),
                "faucet_controller": faucet_controller.get_system_stats(),
                "cascade_handler": cascade_handler.get_cascade_metrics()
            },
            context=context,
            fallback=lambda: {
                "rank_logic": {"fallback": True},
                "faucet_controller": {"fallback": True},
                "cascade_handler": cascade_handler.get_cascade_metrics()
            }
        )
        
        return system_stats
        
    except Exception as e:
        raise e


@app.get("/rank-logic/user/{wallet}")
@cascade_error_wrapper
async def get_user_rank_logic(wallet: str):
    """Get user rank-logic data with cascade error handling."""
    try:
        context = CascadeContext(
            request_id=str(uuid.uuid4()),
            wallet_address=wallet,
            operation="get_user_rank_logic",
            context_data={"wallet": wallet}
        )
        
        # Get user rank-logic data with cascade error handling
        user_stats = cascade_handler.cascade_handle_error(
            operation=lambda: rank_logic.get_user_stats(wallet),
            context=context,
            fallback=lambda: {
                "wallet": wallet,
                "total_claims": 0,
                "success_rate": 0.0,
                "average_rank": 50.0,
                "fallback_mode": True
            }
        )
        
        return user_stats
        
    except Exception as e:
        raise e


@app.get("/rank-logic/system")
@cascade_error_wrapper
async def get_system_rank_logic():
    """Get system rank-logic data with cascade error handling."""
    try:
        context = CascadeContext(
            request_id=str(uuid.uuid4()),
            operation="get_system_rank_logic",
            context_data={"timestamp": time.time()}
        )
        
        # Get system rank-logic data with cascade error handling
        system_stats = cascade_handler.cascade_handle_error(
            operation=lambda: rank_logic.get_system_stats(),
            context=context,
            fallback=lambda: {
                "total_users": 0,
                "total_claims": 0,
                "average_rank": 50.0,
                "fallback_mode": True
            }
        )
        
        return system_stats
        
    except Exception as e:
        raise e


# Error handling middleware
@app.exception_handler(Exception)
async def cascade_exception_handler(request: Request, exc: Exception):
    """Global exception handler with cascade error handling."""
    request_id = str(uuid.uuid4())
    
    context = CascadeContext(
        request_id=request_id,
        operation="global_exception_handler",
        context_data={
            "path": request.url.path,
            "method": request.method,
            "error_type": type(exc).__name__
        }
    )
    
    # Handle with cascade error recovery
    result = cascade_handler.cascade_handle_error(
        operation=lambda: raise_exception(exc),
        context=context,
        fallback=lambda: {
            "success": False,
            "error": "Internal server error",
            "error_type": "cascade_fallback",
            "request_id": request_id
        }
    )
    
    return Response(
        content=str(result),
        status_code=500,
        media_type="application/json"
    )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000) 