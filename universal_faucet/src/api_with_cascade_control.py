#!/usr/bin/env python3
"""
Universal Faucet - Enhanced API with Cascade Control Plane
=========================================================

FastAPI application with advanced cascade control plane integration,
feedback loops, checkpointing, and formal safety guarantees.
"""

import sys
import time
import uuid
import numpy as np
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
from cascade_control_plane import (
    CascadeControlPlane, CascadeState, CheckpointType, MitigationAction,
    CausalAttribution, MitigationPolicy, CascadeCheckpoint
)


# Pydantic models
class CascadeInput(BaseModel):
    """Input data for cascade control plane."""
    feature_transform: Dict[str, float] = Field(..., description="Feature transform data")
    model_input: Dict[str, float] = Field(..., description="Model input data")
    model_output: Dict[str, float] = Field(..., description="Model output data")
    downstream_degraded: bool = Field(False, description="Downstream degradation flag")


class CascadeResponse(BaseModel):
    """Response from cascade control plane."""
    cascade_id: str
    state: str
    posteriors: Dict[str, float]
    downstream_degraded: bool
    attribution: Optional[Dict[str, Any]] = None
    mitigation_action: Optional[Dict[str, Any]] = None
    outcome: Optional[Dict[str, Any]] = None


class CheckpointRequest(BaseModel):
    """Request to create checkpoint."""
    checkpoint_type: str = Field("candidate", description="Checkpoint type")
    cascade_id: Optional[str] = Field(None, description="Cascade ID")


class CheckpointResponse(BaseModel):
    """Response from checkpoint operation."""
    success: bool
    checkpoint_id: Optional[str] = None
    message: str


class RollbackRequest(BaseModel):
    """Request to rollback system."""
    checkpoint_id: Optional[str] = Field(None, description="Checkpoint ID to rollback to")


class RollbackResponse(BaseModel):
    """Response from rollback operation."""
    success: bool
    message: str
    checkpoint_id: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    overall: str
    components: Dict[str, str]
    control_metrics: Optional[Dict[str, Any]] = None


# Initialize FastAPI app
app = FastAPI(
    title="Universal Faucet API with Cascade Control Plane",
    description="Intelligent faucet with cascade control plane",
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

# Initialize cascade control plane
cascade_control = CascadeControlPlane(
    enable_feedback_loops=True,
    enable_checkpointing=True,
    enable_formal_guards=True
)


# API Endpoints with cascade control plane
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint with cascade control plane metrics."""
    try:
        # Check rank-logic health
        rank_logic_stats = rank_logic.get_system_stats()
        
        # Check controller health
        controller_health = faucet_controller.health_check()
        
        # Get control plane metrics
        control_metrics = cascade_control.get_control_metrics()
        
        overall_health = "healthy"
        if controller_health.get("overall") != "healthy":
            overall_health = "degraded"
        
        # Check for control plane issues
        if control_metrics.get('oscillation_detected', False):
            overall_health = "degraded"
        
        return HealthResponse(
            overall=overall_health,
            components={
                "rank_logic": "healthy" if rank_logic_stats else "degraded",
                "faucet_controller": controller_health.get("overall", "unknown"),
                "cascade_control_plane": "healthy"
            },
            control_metrics=control_metrics
        )
        
    except Exception as e:
        return HealthResponse(
            overall="degraded",
            components={
                "rank_logic": "unknown",
                "faucet_controller": "unknown",
                "cascade_control_plane": "unknown"
            },
            control_metrics={"error": str(e)}
        )


@app.post("/cascade/cycle", response_model=CascadeResponse)
async def execute_cascade_cycle(request: CascadeInput):
    """Execute one cascade control cycle."""
    try:
        # Prepare input data
        input_data = {
            'feature_transform': request.feature_transform,
            'model_input': request.model_input,
            'model_output': request.model_output,
            'downstream_degraded': request.downstream_degraded
        }
        
        # Execute cascade cycle
        result = cascade_control.cascade_cycle(input_data)
        
        # Prepare response
        response = CascadeResponse(
            cascade_id=result.get('cascade_id', ''),
            state=result.get('state', 'unknown'),
            posteriors=result.get('posteriors', {}),
            downstream_degraded=result.get('downstream_degraded', False)
        )
        
        # Add attribution if available
        if result.get('attribution'):
            attribution = result['attribution']
            response.attribution = {
                'upstream_component': attribution.upstream_component,
                'downstream_component': attribution.downstream_component,
                'confidence': attribution.confidence,
                'contribution_score': attribution.contribution_score,
                'temporal_alignment': attribution.temporal_alignment,
                'causal_strength': attribution.causal_strength,
                'counterfactual_effect': attribution.counterfactual_effect,
                'attribution_entropy': attribution.attribution_entropy,
                'attribution_chain': attribution.attribution_chain
            }
        
        # Add mitigation action if available
        if result.get('mitigation_action'):
            action = result['mitigation_action']
            response.mitigation_action = {
                'action': action.action.value,
                'confidence': action.confidence,
                'expected_reward': action.expected_reward,
                'cost': action.cost,
                'risk': action.risk,
                'rationale': action.rationale,
                'parameters': action.parameters
            }
        
        # Add outcome if available
        if result.get('outcome'):
            response.outcome = result['outcome']
        
        return response
        
    except Exception as e:
        return CascadeResponse(
            cascade_id='',
            state='error',
            posteriors={},
            downstream_degraded=False,
            attribution=None,
            mitigation_action=None,
            outcome={'error': str(e)}
        )


@app.get("/cascade/status")
async def get_cascade_status():
    """Get cascade control plane status."""
    try:
        metrics = cascade_control.get_control_metrics()
        
        return {
            "status": "healthy",
            "metrics": metrics,
            "current_state": cascade_control.current_state.value,
            "cascade_id": cascade_control.cascade_id,
            "active_fallbacks": cascade_control.active_fallbacks,
            "active_gates": cascade_control.active_gates
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


@app.get("/cascade/metrics")
async def get_cascade_metrics():
    """Get detailed cascade control plane metrics."""
    try:
        metrics = cascade_control.get_control_metrics()
        
        # Calculate additional metrics
        total_actions = metrics.get('action_count', 0)
        total_attributions = metrics.get('attribution_count', 0)
        checkpoint_count = metrics.get('checkpoint_count', 0)
        oscillation_detected = metrics.get('oscillation_detected', False)
        
        cascade_statistics = {
            "total_actions": total_actions,
            "total_attributions": total_attributions,
            "checkpoint_count": checkpoint_count,
            "oscillation_detected": oscillation_detected,
            "action_rate": total_actions / max(1, total_attributions),
            "attribution_rate": total_attributions / max(1, total_actions)
        }
        
        return {
            "metrics": metrics,
            "cascade_statistics": cascade_statistics,
            "belief_network": {
                "drift_posteriors": cascade_control.belief_network.drift_posteriors,
                "transmission_weights": cascade_control.belief_network.transmission_weights,
                "uncertainty_quantification": cascade_control.belief_network.uncertainty_quantification
            },
            "attribution_engine": {
                "attribution_history_count": len(cascade_control.attribution_engine.attribution_history),
                "counterfactual_cache_size": len(cascade_control.attribution_engine.counterfactual_cache)
            },
            "mitigation_policy": {
                "policy_type": cascade_control.mitigation_policy.policy_type,
                "action_history_count": len(cascade_control.mitigation_policy.action_history),
                "policy_params": cascade_control.mitigation_policy.policy_params
            },
            "checkpoint_manager": {
                "checkpoint_count": len(cascade_control.checkpoint_manager.checkpoints),
                "checkpoint_history": cascade_control.checkpoint_manager.checkpoint_history
            }
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.post("/cascade/checkpoint", response_model=CheckpointResponse)
async def create_checkpoint(request: CheckpointRequest):
    """Create a system checkpoint."""
    try:
        # Map checkpoint type
        checkpoint_type_map = {
            "candidate": CheckpointType.CANDIDATE,
            "stable": CheckpointType.STABLE,
            "fallback_baseline": CheckpointType.FALLBACK_BASELINE,
            "rollback": CheckpointType.ROLLBACK
        }
        
        checkpoint_type = checkpoint_type_map.get(request.checkpoint_type, CheckpointType.CANDIDATE)
        
        # Get system health
        system_health = {
            'state': cascade_control.current_state.value,
            'active_fallbacks': len(cascade_control.active_fallbacks),
            'active_gates': len(cascade_control.active_gates),
            'timestamp': time.time()
        }
        
        # Create checkpoint
        checkpoint = cascade_control.checkpoint_manager.create_checkpoint(
            cascade_id=request.cascade_id or cascade_control.cascade_id or str(uuid.uuid4()),
            checkpoint_type=checkpoint_type,
            belief_network=cascade_control.belief_network,
            mitigation_policy=cascade_control.mitigation_policy,
            active_fallbacks=cascade_control.active_fallbacks,
            active_gates=cascade_control.active_gates,
            system_health=system_health
        )
        
        return CheckpointResponse(
            success=True,
            checkpoint_id=checkpoint.checkpoint_id,
            message=f"Created {checkpoint_type.value} checkpoint: {checkpoint.checkpoint_id}"
        )
        
    except Exception as e:
        return CheckpointResponse(
            success=False,
            message=f"Checkpoint creation error: {str(e)}"
        )


@app.post("/cascade/rollback", response_model=RollbackResponse)
async def rollback_system(request: RollbackRequest):
    """Rollback system to a checkpoint."""
    try:
        if request.checkpoint_id:
            # Rollback to specific checkpoint
            success = cascade_control.checkpoint_manager.rollback_to_checkpoint(request.checkpoint_id)
            
            if success:
                return RollbackResponse(
                    success=True,
                    message=f"Rolled back to checkpoint: {request.checkpoint_id}",
                    checkpoint_id=request.checkpoint_id
                )
            else:
                return RollbackResponse(
                    success=False,
                    message=f"Failed to rollback to checkpoint: {request.checkpoint_id}"
                )
        else:
            # Rollback to latest stable checkpoint
            stable_checkpoint = cascade_control.checkpoint_manager.get_latest_stable_checkpoint()
            
            if stable_checkpoint:
                success = cascade_control.checkpoint_manager.rollback_to_checkpoint(stable_checkpoint.checkpoint_id)
                
                if success:
                    return RollbackResponse(
                        success=True,
                        message=f"Rolled back to latest stable checkpoint: {stable_checkpoint.checkpoint_id}",
                        checkpoint_id=stable_checkpoint.checkpoint_id
                    )
                else:
                    return RollbackResponse(
                        success=False,
                        message="Failed to rollback to latest stable checkpoint"
                    )
            else:
                return RollbackResponse(
                    success=False,
                    message="No stable checkpoint available for rollback"
                )
        
    except Exception as e:
        return RollbackResponse(
            success=False,
            message=f"Rollback error: {str(e)}"
        )


@app.get("/cascade/checkpoints")
async def get_checkpoints():
    """Get all available checkpoints."""
    try:
        checkpoints = cascade_control.checkpoint_manager.checkpoints
        
        checkpoint_list = []
        for checkpoint_id, checkpoint in checkpoints.items():
            checkpoint_info = {
                "checkpoint_id": checkpoint.checkpoint_id,
                "cascade_id": checkpoint.cascade_id,
                "timestamp": checkpoint.timestamp,
                "checkpoint_type": checkpoint.checkpoint_type.value,
                "content_hash": checkpoint.content_hash,
                "metadata": checkpoint.metadata,
                "system_health": checkpoint.system_health
            }
            checkpoint_list.append(checkpoint_info)
        
        # Sort by timestamp (newest first)
        checkpoint_list.sort(key=lambda x: x['timestamp'], reverse=True)
        
        return {
            "checkpoints": checkpoint_list,
            "total_checkpoints": len(checkpoint_list),
            "checkpoint_history": cascade_control.checkpoint_manager.checkpoint_history
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.get("/cascade/checkpoint/{checkpoint_id}")
async def get_checkpoint(checkpoint_id: str):
    """Get specific checkpoint details."""
    try:
        if checkpoint_id not in cascade_control.checkpoint_manager.checkpoints:
            return {
                "error": f"Checkpoint not found: {checkpoint_id}"
            }
        
        checkpoint = cascade_control.checkpoint_manager.checkpoints[checkpoint_id]
        
        return {
            "checkpoint_id": checkpoint.checkpoint_id,
            "cascade_id": checkpoint.cascade_id,
            "timestamp": checkpoint.timestamp,
            "checkpoint_type": checkpoint.checkpoint_type.value,
            "drift_posteriors": checkpoint.drift_posteriors,
            "transmission_weights": checkpoint.transmission_weights,
            "mitigation_policy_params": checkpoint.mitigation_policy_params,
            "active_fallbacks": checkpoint.active_fallbacks,
            "active_gates": checkpoint.active_gates,
            "system_health": checkpoint.system_health,
            "content_hash": checkpoint.content_hash,
            "metadata": checkpoint.metadata
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.post("/cascade/mitigate")
async def trigger_mitigation(component: str, action_type: str = "auto"):
    """Trigger manual mitigation for a component."""
    try:
        # Create synthetic attribution
        attribution = CausalAttribution(
            upstream_component=component,
            downstream_component="downstream_component",
            confidence=0.8,
            contribution_score=0.7,
            temporal_alignment=0.8,
            causal_strength=0.6,
            counterfactual_effect=0.3,
            attribution_entropy=0.2,
            attribution_chain=[component, "downstream_component"]
        )
        
        # Select mitigation action
        if action_type == "auto":
            mitigation_action = cascade_control.mitigation_policy.select_action(
                attribution, cascade_control.belief_network, cascade_control.current_state
            )
        else:
            # Manual action selection
            action_map = {
                "partial_gating": MitigationAction.PARTIAL_GATING,
                "fallback_substitution": MitigationAction.FALLBACK_SUBSTITUTION,
                "selective_retraining": MitigationAction.SELECTIVE_RETRAINING,
                "snapshot_rollback": MitigationAction.SNAPSHOT_ROLLBACK,
                "probing": MitigationAction.PROBING
            }
            
            action = action_map.get(action_type, MitigationAction.PROBING)
            mitigation_action = MitigationPolicy(
                action=action,
                confidence=0.8,
                expected_reward=0.6,
                cost=0.3,
                risk=0.4,
                rationale=f"Manual mitigation: {action_type}",
                parameters={"manual": True, "action_type": action_type}
            )
        
        # Apply mitigation
        outcome = cascade_control._apply_mitigation(mitigation_action)
        
        # Execute feedback loop
        cascade_control._feedback_loop(attribution, outcome)
        
        return {
            "success": True,
            "component": component,
            "action": mitigation_action.action.value,
            "outcome": outcome,
            "attribution": {
                "upstream_component": attribution.upstream_component,
                "downstream_component": attribution.downstream_component,
                "confidence": attribution.confidence,
                "contribution_score": attribution.contribution_score
            }
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.post("/cascade/reverse")
async def trigger_reverse_cascade():
    """Trigger reverse cascade recovery."""
    try:
        # Execute reverse cascade
        cascade_control._reverse_cascade()
        
        return {
            "success": True,
            "message": "Reverse cascade triggered",
            "current_state": cascade_control.current_state.value
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.get("/cascade/oscillation")
async def get_oscillation_status():
    """Get oscillation detection status."""
    try:
        oscillation_detector = cascade_control.mitigation_policy.oscillation_detector
        is_oscillating = oscillation_detector.is_oscillating()
        
        return {
            "is_oscillating": is_oscillating,
            "oscillation_count": oscillation_detector.oscillation_count,
            "oscillation_threshold": oscillation_detector.oscillation_threshold,
            "state_history": [state.value for state in oscillation_detector.state_history],
            "state_history_count": len(oscillation_detector.state_history)
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.post("/cascade/reset")
async def reset_cascade_control():
    """Reset cascade control plane state."""
    try:
        # Reset control plane
        cascade_control.current_state = CascadeState.STABLE
        cascade_control.cascade_id = None
        cascade_control.active_fallbacks.clear()
        cascade_control.active_gates.clear()
        
        # Reset belief network
        cascade_control.belief_network.drift_posteriors.clear()
        cascade_control.belief_network.transmission_weights.clear()
        cascade_control.belief_network.uncertainty_quantification.clear()
        
        # Reset attribution engine
        cascade_control.attribution_engine.attribution_history.clear()
        cascade_control.attribution_engine.counterfactual_cache.clear()
        
        # Reset mitigation policy
        cascade_control.mitigation_policy.action_history.clear()
        cascade_control.mitigation_policy.policy_params.clear()
        
        # Reset oscillation detector
        cascade_control.mitigation_policy.oscillation_detector.state_history.clear()
        cascade_control.mitigation_policy.oscillation_detector.oscillation_count = 0
        
        return {
            "success": True,
            "message": "Cascade control plane reset successfully"
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000) 