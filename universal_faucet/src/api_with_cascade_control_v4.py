#!/usr/bin/env python3
"""
Universal Faucet - Enhanced API with Cascade Control Plane v4
============================================================

FastAPI application with advanced cascade control plane v4 integration,
formal guarantees, self-tuning control, and causal reasoning.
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
from cascade_control_plane_v4 import (
    CascadeControlPlane, CascadeState, DriftLatentVariable, TransmissionKernel,
    ProbabilisticBeliefNetwork, CausalAttributionEngine, MitigationPolicyEngine,
    DualFeedbackSystem, CheckpointManager, OscillationGuard, AnticipatoryForecaster
)


# Pydantic models
class CascadeInput(BaseModel):
    """Input data for cascade control plane v4."""
    feature_transform: Dict[str, float] = Field(..., description="Feature transform data")
    model_input: Dict[str, float] = Field(..., description="Model input data")
    model_output: Dict[str, float] = Field(..., description="Model output data")
    downstream_degraded: bool = Field(False, description="Downstream degradation flag")


class CascadeResponse(BaseModel):
    """Response from cascade control plane v4."""
    cascade_id: str
    state: str
    posteriors: Dict[str, float]
    downstream_degraded: bool
    attribution: Optional[Dict[str, Any]] = None
    mitigation_action: Optional[Dict[str, Any]] = None
    outcome: Optional[Dict[str, Any]] = None
    heat_forecast: Optional[Dict[str, float]] = None


class BeliefNetworkRequest(BaseModel):
    """Request to add nodes/edges to belief network."""
    nodes: List[str] = Field(..., description="List of node IDs")
    edges: List[Dict[str, str]] = Field(..., description="List of edges [source, target]")


class BeliefNetworkResponse(BaseModel):
    """Response from belief network operations."""
    success: bool
    message: str
    node_count: int
    edge_count: int


class CheckpointRequest(BaseModel):
    """Request to create checkpoint."""
    checkpoint_type: str = Field("candidate", description="Checkpoint type")
    cascade_id: Optional[str] = Field(None, description="Cascade ID")


class CheckpointResponse(BaseModel):
    """Response from checkpoint operation."""
    success: bool
    checkpoint_id: Optional[str] = None
    message: str


class HealthResponse(BaseModel):
    """Health check response."""
    overall: str
    components: Dict[str, str]
    control_metrics: Optional[Dict[str, Any]] = None


# Initialize FastAPI app
app = FastAPI(
    title="Universal Faucet API with Cascade Control Plane v4",
    description="Intelligent faucet with advanced cascade control plane v4",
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

# Initialize cascade control plane v4
cascade_control = CascadeControlPlane()


# API Endpoints with cascade control plane v4
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint with cascade control plane v4 metrics."""
    try:
        # Check rank-logic health
        rank_logic_stats = rank_logic.get_system_stats()
        
        # Check controller health
        controller_health = faucet_controller.health_check()
        
        # Get control plane metrics
        control_metrics = {
            'current_state': cascade_control.current_state.value,
            'cascade_id': cascade_control.cascade_id,
            'node_count': len(cascade_control.belief_network.nodes),
            'edge_count': len(cascade_control.belief_network.edges),
            'checkpoint_count': len(cascade_control.checkpoint_manager.checkpoints),
            'fast_feedback_count': len(cascade_control.feedback_system.fast_feedback_history),
            'slow_feedback_count': len(cascade_control.feedback_system.slow_feedback_history),
            'oscillation_detected': cascade_control.oscillation_guard._is_oscillating()
        }
        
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
                "cascade_control_plane_v4": "healthy"
            },
            control_metrics=control_metrics
        )
        
    except Exception as e:
        return HealthResponse(
            overall="degraded",
            components={
                "rank_logic": "unknown",
                "faucet_controller": "unknown",
                "cascade_control_plane_v4": "unknown"
            },
            control_metrics={"error": str(e)}
        )


@app.post("/cascade/cycle", response_model=CascadeResponse)
async def execute_cascade_cycle(request: CascadeInput):
    """Execute one cascade control cycle v4."""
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
            response.attribution = result['attribution']
        
        # Add mitigation action if available
        if result.get('mitigation_action'):
            response.mitigation_action = result['mitigation_action']
        
        # Add outcome if available
        if result.get('outcome'):
            response.outcome = result['outcome']
        
        # Add heat forecast if available
        if result.get('heat_forecast'):
            response.heat_forecast = result['heat_forecast']
        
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
    """Get cascade control plane v4 status."""
    try:
        control_metrics = {
            'current_state': cascade_control.current_state.value,
            'cascade_id': cascade_control.cascade_id,
            'node_count': len(cascade_control.belief_network.nodes),
            'edge_count': len(cascade_control.belief_network.edges),
            'checkpoint_count': len(cascade_control.checkpoint_manager.checkpoints),
            'fast_feedback_count': len(cascade_control.feedback_system.fast_feedback_history),
            'slow_feedback_count': len(cascade_control.feedback_system.slow_feedback_history),
            'oscillation_detected': cascade_control.oscillation_guard._is_oscillating()
        }
        
        return {
            "status": "healthy",
            "metrics": control_metrics,
            "belief_network": {
                "nodes": {node_id: {
                    'posterior': node.posterior,
                    'uncertainty': node.uncertainty
                } for node_id, node in cascade_control.belief_network.nodes.items()},
                "edges": {edge: {
                    'weight': kernel.weight
                } for edge, kernel in cascade_control.belief_network.edges.items()}
            },
            "feedback_system": {
                "fast_feedback_history": len(cascade_control.feedback_system.fast_feedback_history),
                "slow_feedback_history": len(cascade_control.feedback_system.slow_feedback_history)
            },
            "oscillation_guard": {
                "is_oscillating": cascade_control.oscillation_guard._is_oscillating(),
                "state_history_count": len(cascade_control.oscillation_guard.state_history)
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


@app.get("/cascade/metrics")
async def get_cascade_metrics():
    """Get detailed cascade control plane v4 metrics."""
    try:
        # Get basic metrics
        node_count = len(cascade_control.belief_network.nodes)
        edge_count = len(cascade_control.belief_network.edges)
        checkpoint_count = len(cascade_control.checkpoint_manager.checkpoints)
        fast_feedback_count = len(cascade_control.feedback_system.fast_feedback_history)
        slow_feedback_count = len(cascade_control.feedback_system.slow_feedback_history)
        oscillation_detected = cascade_control.oscillation_guard._is_oscillating()
        
        # Calculate advanced metrics
        avg_posterior = np.mean([node.posterior for node in cascade_control.belief_network.nodes.values()]) if node_count > 0 else 0.0
        avg_uncertainty = np.mean([node.uncertainty for node in cascade_control.belief_network.nodes.values()]) if node_count > 0 else 0.0
        avg_transmission_weight = np.mean([kernel.weight for kernel in cascade_control.belief_network.edges.values()]) if edge_count > 0 else 0.0
        
        cascade_statistics = {
            "node_count": node_count,
            "edge_count": edge_count,
            "checkpoint_count": checkpoint_count,
            "fast_feedback_count": fast_feedback_count,
            "slow_feedback_count": slow_feedback_count,
            "oscillation_detected": oscillation_detected,
            "avg_posterior": avg_posterior,
            "avg_uncertainty": avg_uncertainty,
            "avg_transmission_weight": avg_transmission_weight
        }
        
        return {
            "metrics": cascade_statistics,
            "belief_network": {
                "nodes": {node_id: {
                    'posterior': node.posterior,
                    'uncertainty': node.uncertainty,
                    'evidence_history_count': len(node.evidence_history)
                } for node_id, node in cascade_control.belief_network.nodes.items()},
                "edges": {edge: {
                    'weight': kernel.weight,
                    'history_count': len(kernel.history)
                } for edge, kernel in cascade_control.belief_network.edges.items()}
            },
            "attribution_engine": {
                "counterfactual_cache_size": len(cascade_control.attribution_engine.counterfactual_cache),
                "transfer_entropy_cache_size": len(cascade_control.attribution_engine.transfer_entropy_cache)
            },
            "mitigation_policy": {
                "policy_type": cascade_control.mitigation_policy.policy_type,
                "mitigation_history_count": len(cascade_control.mitigation_policy.mitigation_history)
            },
            "feedback_system": {
                "fast_feedback_history": [entry['action'] for entry in list(cascade_control.feedback_system.fast_feedback_history)[-5:]],
                "slow_feedback_history": [entry['effects'] for entry in list(cascade_control.feedback_system.slow_feedback_history)[-5:]]
            },
            "checkpoint_manager": {
                "checkpoint_count": len(cascade_control.checkpoint_manager.checkpoints),
                "checkpoint_history": cascade_control.checkpoint_manager.checkpoint_history[-5:]
            },
            "oscillation_guard": {
                "is_oscillating": cascade_control.oscillation_guard._is_oscillating(),
                "state_history_count": len(cascade_control.oscillation_guard.state_history),
                "oscillation_threshold": cascade_control.oscillation_guard.oscillation_threshold,
                "min_stabilization_time": cascade_control.oscillation_guard.min_stabilization_time,
                "max_escalation_depth": cascade_control.oscillation_guard.max_escalation_depth
            },
            "forecaster": {
                "transmission_matrix_size": len(cascade_control.forecaster.transmission_matrix),
                "decay_rates_size": len(cascade_control.forecaster.decay_rates)
            }
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.post("/cascade/belief_network", response_model=BeliefNetworkResponse)
async def setup_belief_network(request: BeliefNetworkRequest):
    """Setup belief network with nodes and edges."""
    try:
        # Add nodes
        for node_id in request.nodes:
            cascade_control.belief_network.add_node(node_id)
        
        # Add edges
        for edge in request.edges:
            source = edge.get('source')
            target = edge.get('target')
            if source and target:
                cascade_control.belief_network.add_edge(source, target)
        
        return BeliefNetworkResponse(
            success=True,
            message=f"Belief network setup complete with {len(request.nodes)} nodes and {len(request.edges)} edges",
            node_count=len(cascade_control.belief_network.nodes),
            edge_count=len(cascade_control.belief_network.edges)
        )
        
    except Exception as e:
        return BeliefNetworkResponse(
            success=False,
            message=f"Belief network setup error: {str(e)}",
            node_count=0,
            edge_count=0
        )


@app.post("/cascade/checkpoint", response_model=CheckpointResponse)
async def create_checkpoint(request: CheckpointRequest):
    """Create a system checkpoint."""
    try:
        system_state = {
            'current_state': cascade_control.current_state.value,
            'timestamp': time.time()
        }
        
        checkpoint = cascade_control.checkpoint_manager.create_checkpoint(
            cascade_id=request.cascade_id or cascade_control.cascade_id or str(uuid.uuid4()),
            checkpoint_type=request.checkpoint_type,
            belief_network=cascade_control.belief_network,
            mitigation_policy=cascade_control.mitigation_policy,
            system_state=system_state
        )
        
        return CheckpointResponse(
            success=True,
            checkpoint_id=checkpoint['checkpoint_id'],
            message=f"Created {request.checkpoint_type} checkpoint: {checkpoint['checkpoint_id']}"
        )
        
    except Exception as e:
        return CheckpointResponse(
            success=False,
            message=f"Checkpoint creation error: {str(e)}"
        )


@app.get("/cascade/checkpoints")
async def get_checkpoints():
    """Get all available checkpoints."""
    try:
        checkpoints = cascade_control.checkpoint_manager.checkpoints
        
        checkpoint_list = []
        for checkpoint_id, checkpoint in checkpoints.items():
            checkpoint_info = {
                "checkpoint_id": checkpoint['checkpoint_id'],
                "cascade_id": checkpoint['cascade_id'],
                "timestamp": checkpoint['timestamp'],
                "checkpoint_type": checkpoint['checkpoint_type'],
                "content_hash": checkpoint['content_hash'],
                "merkle_proof": checkpoint['merkle_proof']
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


@app.post("/cascade/mitigate")
async def trigger_mitigation(component: str, action_type: str = "auto"):
    """Trigger manual mitigation for a component."""
    try:
        # Create synthetic attribution
        attribution = {
            'upstream_component': component,
            'downstream_component': "downstream_component",
            'confidence': 0.8,
            'contribution_score': 0.7,
            'temporal_precedence': 0.8,
            'structural_influence': 0.6,
            'counterfactual_effect': 0.3,
            'attribution_entropy': 0.2
        }
        
        # Select mitigation action
        if action_type == "auto":
            mitigation_action = cascade_control.mitigation_policy.select_action(
                attribution, cascade_control.belief_network, cascade_control.current_state
            )
        else:
            # Manual action selection
            action_map = {
                "partial_gating": "partial_gating",
                "fallback_substitution": "fallback_substitution",
                "selective_retraining": "selective_retraining",
                "snapshot_rollback": "snapshot_rollback",
                "probing": "probing"
            }
            
            action = action_map.get(action_type, "probing")
            mitigation_action = {
                "action": action,
                "confidence": 0.8,
                "expected_reward": 0.6,
                "cost": 0.3,
                "risk": 0.4,
                "rationale": f"Manual mitigation: {action_type}",
                "parameters": {"manual": True, "action_type": action_type}
            }
        
        # Apply mitigation
        outcome = cascade_control._apply_mitigation(mitigation_action)
        
        # Execute feedback loops
        cascade_control.feedback_system.fast_feedback(mitigation_action['action'], outcome)
        cascade_control.feedback_system.update_policy(cascade_control.mitigation_policy)
        
        return {
            "success": True,
            "component": component,
            "action": mitigation_action['action'],
            "outcome": outcome,
            "attribution": {
                'upstream_component': attribution['upstream_component'],
                'downstream_component': attribution['downstream_component'],
                'confidence': attribution['confidence'],
                'contribution_score': attribution['contribution_score']
            }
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
        oscillation_guard = cascade_control.oscillation_guard
        is_oscillating = oscillation_guard._is_oscillating()
        
        return {
            "is_oscillating": is_oscillating,
            "oscillation_threshold": oscillation_guard.oscillation_threshold,
            "min_stabilization_time": oscillation_guard.min_stabilization_time,
            "max_escalation_depth": oscillation_guard.max_escalation_depth,
            "state_history": [entry['state'].value for entry in oscillation_guard.state_history[-10:]],
            "state_history_count": len(oscillation_guard.state_history)
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.get("/cascade/forecast")
async def get_heat_forecast():
    """Get anticipatory drift heat forecast."""
    try:
        heat_forecast = cascade_control.forecaster.forecast_drift_heat(cascade_control.belief_network)
        
        return {
            "heat_forecast": heat_forecast,
            "transmission_matrix_size": len(cascade_control.forecaster.transmission_matrix),
            "decay_rates_size": len(cascade_control.forecaster.decay_rates)
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.post("/cascade/reset")
async def reset_cascade_control():
    """Reset cascade control plane v4 state."""
    try:
        # Reset control plane
        cascade_control.current_state = CascadeState.STABLE
        cascade_control.cascade_id = None
        
        # Reset belief network
        cascade_control.belief_network.nodes.clear()
        cascade_control.belief_network.edges.clear()
        
        # Reset attribution engine
        cascade_control.attribution_engine.counterfactual_cache.clear()
        cascade_control.attribution_engine.transfer_entropy_cache.clear()
        
        # Reset mitigation policy
        cascade_control.mitigation_policy.mitigation_history.clear()
        
        # Reset feedback system
        cascade_control.feedback_system.fast_feedback_history.clear()
        cascade_control.feedback_system.slow_feedback_history.clear()
        
        # Reset checkpoint manager
        cascade_control.checkpoint_manager.checkpoints.clear()
        cascade_control.checkpoint_manager.checkpoint_history.clear()
        
        # Reset oscillation guard
        cascade_control.oscillation_guard.state_history.clear()
        
        # Reset forecaster
        cascade_control.forecaster.transmission_matrix.clear()
        cascade_control.forecaster.decay_rates.clear()
        
        return {
            "success": True,
            "message": "Cascade control plane v4 reset successfully"
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000) 