"""
FastAPI HTTP API for Universal Testnet Faucet
============================================

Provides RESTful endpoints for token claiming, status checking, and system monitoring
with integrated rank-logic algorithm and signature verification.
"""

import asyncio
import time
import logging
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

from .faucet_controller import FaucetController, NetworkConfig, ClaimRequest, ClaimResult
from .rank_logic import RankConfig

logger = logging.getLogger(__name__)

# ============ PYDANTIC MODELS ============

class ClaimRequestModel(BaseModel):
    """Request model for claiming tokens."""
    wallet: str = Field(..., description="Wallet address")
    network: str = Field(default="sepolia", description="Network identifier")
    signature: str = Field(..., description="Signature of the message")
    message: str = Field(..., description="Original message that was signed")


class ClaimResponseModel(BaseModel):
    """Response model for claim requests."""
    success: bool
    transaction_hash: Optional[str] = None
    amount: Optional[str] = None
    rank: float = 0.0
    cooldown: int = 0
    reason: str = ""
    error: Optional[str] = None


class UserStatusModel(BaseModel):
    """Model for user status information."""
    wallet: str
    network: str
    rank_logic: Dict
    onchain: Dict
    can_claim: bool


class NetworkStatusModel(BaseModel):
    """Model for network status information."""
    network: str
    connected: bool
    chain_id: Optional[int] = None
    latest_block: Optional[int] = None
    gas_price: Optional[int] = None
    faucet_balance: Optional[float] = None
    config: Dict


class SystemStatsModel(BaseModel):
    """Model for system statistics."""
    rank_logic: Dict
    networks: Dict[str, NetworkStatusModel]
    total_networks: int
    active_networks: int


class HealthCheckModel(BaseModel):
    """Model for health check response."""
    overall: str
    networks: Dict[str, str]
    rank_logic: str
    account: str


# ============ API APPLICATION ============

app = FastAPI(
    title="Universal Testnet Faucet API",
    description="Intelligent, adaptive token distribution across EVM testnets",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global controller instance
controller: Optional[FaucetController] = None


# ============ DEPENDENCIES ============

def get_controller() -> FaucetController:
    """Get the global controller instance."""
    if controller is None:
        raise HTTPException(status_code=503, detail="Controller not initialized")
    return controller


# ============ INITIALIZATION ============

@app.on_event("startup")
async def startup_event():
    """Initialize the faucet controller on startup."""
    global controller
    
    try:
        # Load configuration
        networks = load_network_config()
        rank_config = RankConfig()
        
        # Initialize controller
        controller = FaucetController(networks, rank_config)
        
        logger.info("Universal Faucet API started successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize controller: {e}")
        raise


def load_network_config() -> Dict[str, NetworkConfig]:
    """Load network configuration from environment or defaults."""
    # Default configurations
    networks = {
        "sepolia": NetworkConfig(
            rpc_url="https://sepolia.infura.io/v3/YOUR_KEY",
            chain_id=11155111,
            gas_price="auto",
            amount_per_claim="0.1 ETH",
            contract_address="",  # Set after deployment
            private_key=""  # Set from environment
        ),
        "goerli": NetworkConfig(
            rpc_url="https://goerli.infura.io/v3/YOUR_KEY",
            chain_id=5,
            gas_price="auto",
            amount_per_claim="0.1 ETH",
            contract_address="",
            private_key=""
        ),
        "local": NetworkConfig(
            rpc_url="http://localhost:8545",
            chain_id=31337,
            gas_price="auto",
            amount_per_claim="1 ETH",
            contract_address="",
            private_key=""
        )
    }
    
    # TODO: Load from environment variables or config file
    return networks


# ============ HEALTH CHECK ENDPOINTS ============

@app.get("/health", response_model=HealthCheckModel)
async def health_check():
    """Get system health status."""
    controller = get_controller()
    return controller.health_check()


@app.get("/health/detailed")
async def detailed_health_check():
    """Get detailed health information."""
    controller = get_controller()
    
    health = controller.health_check()
    system_stats = controller.get_system_stats()
    
    return {
        "health": health,
        "system_stats": system_stats,
        "timestamp": time.time()
    }


# ============ CLAIM ENDPOINTS ============

@app.post("/claim", response_model=ClaimResponseModel)
async def claim_tokens(
    request: ClaimRequestModel,
    background_tasks: BackgroundTasks,
    controller: FaucetController = Depends(get_controller)
):
    """
    Claim tokens from the faucet.
    
    This endpoint processes token claims using the rank-logic algorithm
    for intelligent distribution and abuse prevention.
    """
    try:
        # Create claim request
        claim_request = ClaimRequest(
            wallet=request.wallet,
            network=request.network,
            signature=request.signature,
            message=request.message,
            timestamp=time.time()
        )
        
        # Process claim
        result = await controller.process_claim_request(claim_request)
        
        # Convert to response model
        response = ClaimResponseModel(
            success=result.success,
            transaction_hash=result.transaction_hash,
            amount=result.amount,
            rank=result.rank,
            cooldown=result.cooldown,
            reason=result.reason,
            error=result.error
        )
        
        # Log claim attempt
        logger.info(f"Claim attempt for {request.wallet} on {request.network}: {result.success}")
        
        return response
        
    except Exception as e:
        logger.error(f"Error processing claim: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/claim/batch")
async def batch_claim_tokens(
    requests: List[ClaimRequestModel],
    controller: FaucetController = Depends(get_controller)
):
    """
    Process multiple claim requests in batch.
    
    This endpoint allows for efficient processing of multiple claims,
    useful for testing or bulk operations.
    """
    try:
        results = []
        
        for request_model in requests:
            # Create claim request
            claim_request = ClaimRequest(
                wallet=request_model.wallet,
                network=request_model.network,
                signature=request_model.signature,
                message=request_model.message,
                timestamp=time.time()
            )
            
            # Process claim
            result = await controller.process_claim_request(claim_request)
            
            # Convert to response model
            response = ClaimResponseModel(
                success=result.success,
                transaction_hash=result.transaction_hash,
                amount=result.amount,
                rank=result.rank,
                cooldown=result.cooldown,
                reason=result.reason,
                error=result.error
            )
            
            results.append(response)
        
        return {
            "batch_results": results,
            "total_requests": len(requests),
            "successful_claims": sum(1 for r in results if r.success)
        }
        
    except Exception as e:
        logger.error(f"Error processing batch claims: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ STATUS ENDPOINTS ============

@app.get("/status/user/{wallet}", response_model=UserStatusModel)
async def get_user_status(
    wallet: str,
    network: str = "sepolia",
    controller: FaucetController = Depends(get_controller)
):
    """
    Get comprehensive user status and statistics.
    
    Returns rank-logic information, on-chain data, and claim eligibility.
    """
    try:
        status = controller.get_user_status(wallet, network)
        
        # Convert to response model
        response = UserStatusModel(
            wallet=status['wallet'],
            network=status['network'],
            rank_logic=status['rank_logic'],
            onchain=status['onchain'],
            can_claim=status['can_claim']
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error getting user status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status/network/{network}", response_model=NetworkStatusModel)
async def get_network_status(
    network: str,
    controller: FaucetController = Depends(get_controller)
):
    """
    Get network status and statistics.
    
    Returns connection status, blockchain info, and faucet balance.
    """
    try:
        status = controller.get_network_status(network)
        
        if 'error' in status:
            raise HTTPException(status_code=404, detail=status['error'])
        
        # Convert to response model
        response = NetworkStatusModel(
            network=status['network'],
            connected=status['connected'],
            chain_id=status.get('chain_id'),
            latest_block=status.get('latest_block'),
            gas_price=status.get('gas_price'),
            faucet_balance=status.get('faucet_balance'),
            config=status['config']
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting network status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status/system", response_model=SystemStatsModel)
async def get_system_stats(
    controller: FaucetController = Depends(get_controller)
):
    """
    Get comprehensive system statistics.
    
    Returns rank-logic stats, network status, and overall metrics.
    """
    try:
        stats = controller.get_system_stats()
        
        if 'error' in stats:
            raise HTTPException(status_code=500, detail=stats['error'])
        
        # Convert networks to response models
        networks = {}
        for network_name, network_stats in stats['networks'].items():
            if 'error' not in network_stats:
                networks[network_name] = NetworkStatusModel(
                    network=network_stats['network'],
                    connected=network_stats['connected'],
                    chain_id=network_stats.get('chain_id'),
                    latest_block=network_stats.get('latest_block'),
                    gas_price=network_stats.get('gas_price'),
                    faucet_balance=network_stats.get('faucet_balance'),
                    config=network_stats['config']
                )
        
        # Convert to response model
        response = SystemStatsModel(
            rank_logic=stats['rank_logic'],
            networks=networks,
            total_networks=stats['total_networks'],
            active_networks=stats['active_networks']
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting system stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ RANK-LOGIC ENDPOINTS ============

@app.get("/rank-logic/user/{wallet}")
async def get_user_rank_logic(
    wallet: str,
    controller: FaucetController = Depends(get_controller)
):
    """
    Get detailed rank-logic information for a user.
    
    Returns hierarchical response, dynamic rank, and historical data.
    """
    try:
        # Get current hierarchical response and rank
        current_time = time.time()
        hierarchical_response, dynamic_rank = controller.rank_logic.compute_hierarchical_response(
            current_time, wallet
        )
        
        # Get user stats
        user_stats = controller.rank_logic.get_user_stats(wallet)
        
        return {
            "wallet": wallet,
            "hierarchical_response": hierarchical_response,
            "dynamic_rank": dynamic_rank,
            "user_stats": user_stats,
            "timestamp": current_time
        }
        
    except Exception as e:
        logger.error(f"Error getting rank-logic info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/rank-logic/system")
async def get_system_rank_logic(
    controller: FaucetController = Depends(get_controller)
):
    """
    Get system-wide rank-logic statistics.
    
    Returns overall metrics, category distribution, and performance data.
    """
    try:
        stats = controller.rank_logic.get_system_stats()
        
        return {
            "system_stats": stats,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error getting system rank-logic: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ ADMIN ENDPOINTS ============

@app.post("/admin/network/update")
async def update_network_config(
    network: str,
    config: Dict,
    controller: FaucetController = Depends(get_controller)
):
    """
    Update network configuration (admin only).
    
    Allows dynamic updates to network settings without restart.
    """
    try:
        # Convert dict to NetworkConfig
        network_config = NetworkConfig(
            rpc_url=config.get('rpc_url', ''),
            chain_id=config.get('chain_id', 1),
            gas_price=config.get('gas_price', 'auto'),
            amount_per_claim=config.get('amount_per_claim', '0.1 ETH'),
            contract_address=config.get('contract_address', ''),
            private_key=config.get('private_key', '')
        )
        
        # Update configuration
        controller.update_network_config(network, network_config)
        
        return {"message": f"Network {network} configuration updated successfully"}
        
    except Exception as e:
        logger.error(f"Error updating network config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ ERROR HANDLERS ============

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)}
    )


# ============ MAIN ENTRY POINT ============

if __name__ == "__main__":
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    ) 