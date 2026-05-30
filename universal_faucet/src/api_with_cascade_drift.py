#!/usr/bin/env python3
"""
Universal Faucet - Enhanced API with Cascade Drift Detection
===========================================================

FastAPI application with advanced cascade drift detection integration,
Bayesian inference, causal attribution, and adaptive mitigation.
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
from cascade_drift_detection import (
    CascadeDriftDetector, DriftDetector, DriftState, DriftMethod, 
    DriftAttribution, CascadeEvent
)


# Pydantic models
class DriftRequest(BaseModel):
    component: str = Field(..., description="Component name")
    data: List[float] = Field(..., description="Current batch data")
    method: str = Field("psi", description="Drift detection method")


class DriftResponse(BaseModel):
    success: bool
    message: str
    state: Optional[str] = None
    score: Optional[float] = None
    confidence: Optional[float] = None
    attribution: Optional[Dict[str, Any]] = None


class HealthResponse(BaseModel):
    overall: str
    components: Dict[str, str]
    drift_metrics: Optional[Dict[str, Any]] = None


# Initialize FastAPI app
app = FastAPI(
    title="Universal Faucet API with Cascade Drift Detection",
    description="Intelligent faucet with cascade drift detection",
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

# Initialize cascade drift detector
cascade_drift = CascadeDriftDetector(
    enable_bayesian_inference=True,
    enable_causal_attribution=True,
    enable_adaptive_mitigation=True
)

# Initialize drift detectors for key components
def initialize_drift_detectors():
    """Initialize drift detectors for key components."""
    # Feature transform drift detector
    cascade_drift.add_component(
        "feature_transform",
        np.random.normal(0, 1, 1000),  # Reference distribution
        method=DriftMethod.PSI,
        threshold=0.1
    )
    
    # Model input drift detector
    cascade_drift.add_component(
        "model_input",
        np.random.normal(0, 1, 1000),  # Reference distribution
        method=DriftMethod.KL_DIVERGENCE,
        threshold=0.15
    )
    
    # Model output drift detector
    cascade_drift.add_component(
        "model_output",
        np.random.normal(0, 1, 1000),  # Reference distribution
        method=DriftMethod.WASSERSTEIN,
        threshold=0.2
    )
    
    # Rank logic drift detector
    cascade_drift.add_component(
        "rank_logic",
        np.random.normal(0, 1, 1000),  # Reference distribution
        method=DriftMethod.CUSUM,
        threshold=0.12
    )
    
    # Faucet controller drift detector
    cascade_drift.add_component(
        "faucet_controller",
        np.random.normal(0, 1, 1000),  # Reference distribution
        method=DriftMethod.ADWIN,
        threshold=0.18
    )
    
    # Add dependencies
    cascade_drift.add_dependency("feature_transform", "model_input", weight=0.8)
    cascade_drift.add_dependency("model_input", "model_output", weight=0.9)
    cascade_drift.add_dependency("rank_logic", "model_input", weight=0.7)
    cascade_drift.add_dependency("faucet_controller", "model_output", weight=0.6)

# Initialize drift detectors
initialize_drift_detectors()


# Drift detection operations
async def detect_feature_transform_drift(data: List[float]) -> DriftState:
    """Detect drift in feature transform component."""
    try:
        current_batch = np.array(data)
        state = cascade_drift.update_component("feature_transform", current_batch)
        return state
    except Exception as e:
        print(f"Feature transform drift detection error: {e}")
        return DriftState.STABLE


async def detect_model_input_drift(data: List[float]) -> DriftState:
    """Detect drift in model input component."""
    try:
        current_batch = np.array(data)
        state = cascade_drift.update_component("model_input", current_batch)
        return state
    except Exception as e:
        print(f"Model input drift detection error: {e}")
        return DriftState.STABLE


async def detect_model_output_drift(data: List[float]) -> DriftState:
    """Detect drift in model output component."""
    try:
        current_batch = np.array(data)
        state = cascade_drift.update_component("model_output", current_batch)
        return state
    except Exception as e:
        print(f"Model output drift detection error: {e}")
        return DriftState.STABLE


async def detect_rank_logic_drift(data: List[float]) -> DriftState:
    """Detect drift in rank logic component."""
    try:
        current_batch = np.array(data)
        state = cascade_drift.update_component("rank_logic", current_batch)
        return state
    except Exception as e:
        print(f"Rank logic drift detection error: {e}")
        return DriftState.STABLE


async def detect_faucet_controller_drift(data: List[float]) -> DriftState:
    """Detect drift in faucet controller component."""
    try:
        current_batch = np.array(data)
        state = cascade_drift.update_component("faucet_controller", current_batch)
        return state
    except Exception as e:
        print(f"Faucet controller drift detection error: {e}")
        return DriftState.STABLE


# API Endpoints with cascade drift detection
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint with drift detection metrics."""
    try:
        # Check rank-logic health
        rank_logic_stats = rank_logic.get_system_stats()
        
        # Check controller health
        controller_health = faucet_controller.health_check()
        
        # Get drift detection metrics
        drift_metrics = cascade_drift.get_drift_metrics()
        
        overall_health = "healthy"
        if controller_health.get("overall") != "healthy":
            overall_health = "degraded"
        
        # Check for drifting components
        drifting_components = drift_metrics.get("drifting_components", 0)
        if drifting_components > 0:
            overall_health = "degraded"
        
        return HealthResponse(
            overall=overall_health,
            components={
                "rank_logic": "healthy" if rank_logic_stats else "degraded",
                "faucet_controller": controller_health.get("overall", "unknown"),
                "drift_detection": "healthy"
            },
            drift_metrics=drift_metrics
        )
        
    except Exception as e:
        return HealthResponse(
            overall="degraded",
            components={
                "rank_logic": "unknown",
                "faucet_controller": "unknown",
                "drift_detection": "unknown"
            },
            drift_metrics={"error": str(e)}
        )


@app.post("/drift/detect", response_model=DriftResponse)
async def detect_drift(request: DriftRequest):
    """Detect drift for a specific component."""
    try:
        # Map method string to DriftMethod enum
        method_map = {
            "psi": DriftMethod.PSI,
            "kl_divergence": DriftMethod.KL_DIVERGENCE,
            "wasserstein": DriftMethod.WASSERSTEIN,
            "cusum": DriftMethod.CUSUM,
            "adwin": DriftMethod.ADWIN,
            "ddm": DriftMethod.DDM
        }
        
        method = method_map.get(request.method, DriftMethod.PSI)
        
        # Detect drift based on component
        if request.component == "feature_transform":
            state = await detect_feature_transform_drift(request.data)
        elif request.component == "model_input":
            state = await detect_model_input_drift(request.data)
        elif request.component == "model_output":
            state = await detect_model_output_drift(request.data)
        elif request.component == "rank_logic":
            state = await detect_rank_logic_drift(request.data)
        elif request.component == "faucet_controller":
            state = await detect_faucet_controller_drift(request.data)
        else:
            return DriftResponse(
                success=False,
                message=f"Unknown component: {request.component}",
                state="unknown"
            )
        
        # Get drift score and confidence
        detector = cascade_drift.drift_detectors.get(request.component)
        score = 0.0
        confidence = 0.0
        
        if detector:
            # Compute current drift score
            current_batch = np.array(request.data)
            score = detector._compute_drift_score(current_batch)
            confidence = cascade_drift.drift_posteriors.get(request.component, 0.0)
        
        # Check for attribution if drifting
        attribution = None
        if state == DriftState.DRIFTING:
            # Find downstream components
            downstream_components = cascade_drift.dependency_graph.get(request.component, [])
            for downstream in downstream_components:
                if downstream in cascade_drift.drift_detectors:
                    downstream_detector = cascade_drift.drift_detectors[downstream]
                    if downstream_detector.state == DriftState.DRIFTING:
                        # Compute attribution
                        attribution_result = cascade_drift._compute_attribution(
                            request.component, downstream
                        )
                        attribution = {
                            "upstream": attribution_result.upstream_component,
                            "downstream": attribution_result.downstream_component,
                            "confidence": attribution_result.confidence,
                            "contribution_score": attribution_result.contribution_score,
                            "temporal_alignment": attribution_result.temporal_alignment,
                            "causal_strength": attribution_result.causal_strength,
                            "attribution_chain": attribution_result.attribution_chain
                        }
                        break
        
        return DriftResponse(
            success=True,
            message="Drift detection completed",
            state=state.value,
            score=score,
            confidence=confidence,
            attribution=attribution
        )
        
    except Exception as e:
        return DriftResponse(
            success=False,
            message=f"Drift detection error: {str(e)}",
            state="error"
        )


@app.get("/drift/status")
async def get_drift_status():
    """Get cascade drift detection system status."""
    try:
        metrics = cascade_drift.get_drift_metrics()
        
        # Get component states
        component_states = {}
        for component_name, detector in cascade_drift.drift_detectors.items():
            component_states[component_name] = {
                "state": detector.state.value,
                "method": detector.method.value,
                "threshold": detector.threshold,
                "posterior": cascade_drift.drift_posteriors.get(component_name, 0.0)
            }
        
        return {
            "status": "healthy",
            "metrics": metrics,
            "component_states": component_states,
            "dependencies": cascade_drift.dependency_graph,
            "transmission_weights": cascade_drift.transmission_weights
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


@app.get("/drift/metrics")
async def get_drift_metrics():
    """Get detailed drift detection metrics."""
    try:
        metrics = cascade_drift.get_drift_metrics()
        
        # Calculate drift statistics
        total_components = metrics.get("total_components", 0)
        drifting_components = metrics.get("drifting_components", 0)
        recovering_components = metrics.get("recovering_components", 0)
        stable_components = metrics.get("stable_components", 0)
        
        drift_statistics = {
            "total_components": total_components,
            "drifting_components": drifting_components,
            "recovering_components": recovering_components,
            "stable_components": stable_components,
            "drift_rate": drifting_components / total_components if total_components > 0 else 0.0,
            "recovery_rate": recovering_components / total_components if total_components > 0 else 0.0,
            "stability_rate": stable_components / total_components if total_components > 0 else 0.0
        }
        
        return {
            "metrics": metrics,
            "drift_statistics": drift_statistics,
            "posteriors": metrics.get("drift_posteriors", {}),
            "transmission_weights": metrics.get("transmission_weights", {}),
            "cascade_history_count": metrics.get("cascade_history_count", 0)
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.post("/drift/mitigate/{component}")
async def trigger_drift_mitigation(component: str):
    """Trigger drift mitigation for a specific component."""
    try:
        if component not in cascade_drift.drift_detectors:
            return {
                "success": False,
                "error": f"Unknown component: {component}"
            }
        
        detector = cascade_drift.drift_detectors[component]
        
        if detector.state != DriftState.DRIFTING:
            return {
                "success": False,
                "error": f"Component {component} is not drifting (state: {detector.state.value})"
            }
        
        # Find downstream components for attribution
        downstream_components = cascade_drift.dependency_graph.get(component, [])
        attribution = None
        
        for downstream in downstream_components:
            if downstream in cascade_drift.drift_detectors:
                downstream_detector = cascade_drift.drift_detectors[downstream]
                if downstream_detector.state == DriftState.DRIFTING:
                    attribution = cascade_drift._compute_attribution(component, downstream)
                    break
        
        if attribution:
            # Execute mitigation
            cascade_drift._execute_mitigation_actions(attribution)
            
            return {
                "success": True,
                "message": f"Drift mitigation triggered for {component}",
                "attribution": {
                    "upstream": attribution.upstream_component,
                    "downstream": attribution.downstream_component,
                    "confidence": attribution.confidence,
                    "contribution_score": attribution.contribution_score
                }
            }
        else:
            # Mitigate single component
            cascade_drift._gate_component(component)
            cascade_drift._schedule_retraining(component)
            
            return {
                "success": True,
                "message": f"Drift mitigation triggered for {component} (single component)",
                "attribution": None
            }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.post("/drift/recovery/{component}")
async def trigger_drift_recovery(component: str):
    """Trigger drift recovery for a specific component."""
    try:
        if component not in cascade_drift.drift_detectors:
            return {
                "success": False,
                "error": f"Unknown component: {component}"
            }
        
        detector = cascade_drift.drift_detectors[component]
        
        if detector.state == DriftState.STABLE:
            return {
                "success": False,
                "error": f"Component {component} is already stable"
            }
        
        # Simulate recovery
        detector.state = DriftState.RECOVERING
        cascade_drift._emit_event(CascadeEvent.CASCADE_RECOVERY_STEP, {
            "component": component,
            "action": "recovery_initiated",
            "previous_state": DriftState.DRIFTING.value
        })
        
        return {
            "success": True,
            "message": f"Drift recovery initiated for {component}",
            "component": component,
            "previous_state": DriftState.DRIFTING.value,
            "current_state": DriftState.RECOVERING.value
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.get("/drift/events")
async def get_drift_events():
    """Get recent drift detection events."""
    try:
        events = cascade_drift.cascade_history[-10:]  # Last 10 events
        
        return {
            "events": events,
            "total_events": len(cascade_drift.cascade_history),
            "recent_events_count": len(events)
        }
        
    except Exception as e:
        return {
            "error": str(e)
        }


@app.post("/drift/add_component")
async def add_drift_component(component_name: str, method: str = "psi", threshold: float = 0.1):
    """Add a new component to drift detection."""
    try:
        # Generate reference distribution
        reference_distribution = np.random.normal(0, 1, 1000)
        
        # Map method string to DriftMethod enum
        method_map = {
            "psi": DriftMethod.PSI,
            "kl_divergence": DriftMethod.KL_DIVERGENCE,
            "wasserstein": DriftMethod.WASSERSTEIN,
            "cusum": DriftMethod.CUSUM,
            "adwin": DriftMethod.ADWIN,
            "ddm": DriftMethod.DDM
        }
        
        drift_method = method_map.get(method, DriftMethod.PSI)
        
        # Add component
        cascade_drift.add_component(
            component_name,
            reference_distribution,
            method=drift_method,
            threshold=threshold
        )
        
        return {
            "success": True,
            "message": f"Added drift detector for component: {component_name}",
            "component": component_name,
            "method": method,
            "threshold": threshold
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@app.post("/drift/add_dependency")
async def add_drift_dependency(upstream: str, downstream: str, weight: float = 1.0):
    """Add a dependency relationship between components."""
    try:
        cascade_drift.add_dependency(upstream, downstream, weight)
        
        return {
            "success": True,
            "message": f"Added dependency: {upstream} -> {downstream}",
            "upstream": upstream,
            "downstream": downstream,
            "weight": weight
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000) 