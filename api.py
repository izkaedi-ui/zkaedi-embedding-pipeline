"""
Quantum Audio Processing System - FastAPI Backend
================================================

FastAPI backend with WebSocket support, comprehensive error handling,
and integration with the quantum audio processing system.

Author: Audio AI Engineering Team
Version: 2.0.0
"""

import asyncio
import hashlib
import json
import logging
import shutil
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, BackgroundTasks, Dict, List, Optional, Tuple, Union

import uvicorn
# FastAPI and WebSocket imports
from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException
from fastapi import Path as APIPath
from fastapi import Query, UploadFile, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
# Pydantic models
from pydantic import BaseModel, Field
from pydantic.config import ConfigDict

from error_healing_framework import (ErrorContext, ErrorHealingEngine,
                                     QuantumAudioError)
# Import our quantum audio components
from quantum_audio_service import QuantumAudioProcessingService, ServiceConfig
from quantum_feature_store import (FAISSVectorIndex, QuantumFeatureStore,
                                   SQLiteFeatureStorage)

# Type definitions
AudioSignal = Any  # Will be numpy array in practice
ProcessingResult = Dict[str, Any]
TaskStatus = str  # 'pending', 'processing', 'completed', 'failed'

# Constants
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
SUPPORTED_AUDIO_FORMATS = {'.wav', '.mp3', '.flac', '.ogg', '.m4a', '.aac'}
TASK_TIMEOUT_SECONDS = 300  # 5 minutes
WEBSOCKET_HEARTBEAT_INTERVAL = 30  # seconds


# Pydantic Models
class AudioProcessingRequest(BaseModel):
    """Audio processing request model."""
    
    include_spectral: bool = Field(default=True, description="Include spectral analysis")
    include_bpm: bool = Field(default=True, description="Include BPM detection")
    include_embeddings: bool = Field(default=True, description="Include embedding extraction")
    store_features: bool = Field(default=True, description="Store features in feature store")
    
    model_config = ConfigDict(extra='forbid')


class AudioProcessingResponse(BaseModel):
    """Audio processing response model."""
    
    task_id: str = Field(description="Unique task identifier")
    status: str = Field(description="Task status")
    message: str = Field(description="Status message")
    estimated_time_seconds: Optional[int] = Field(default=None, description="Estimated processing time")
    websocket_url: str = Field(description="WebSocket URL for real-time updates")
    
    model_config = ConfigDict(extra='forbid')


class ProcessingResultResponse(BaseModel):
    """Processing result response model."""
    
    success: bool = Field(description="Processing success status")
    processing_time_ms: float = Field(description="Total processing time in milliseconds")
    audio_info: Dict[str, Any] = Field(description="Audio file information")
    spectral_features: Optional[Dict[str, Any]] = Field(default=None, description="Spectral analysis results")
    bpm_result: Optional[Dict[str, Any]] = Field(default=None, description="BPM detection results")
    embeddings: Optional[Dict[str, Any]] = Field(default=None, description="Embedding extraction results")
    errors: List[str] = Field(default_factory=list, description="Processing errors")
    
    model_config = ConfigDict(extra='forbid')


class SimilaritySearchRequest(BaseModel):
    """Similarity search request model."""
    
    query_vector: List[float] = Field(description="Query vector for similarity search")
    k: int = Field(default=10, ge=1, le=100, description="Number of results to return")
    similarity_metric: str = Field(default="cosine", description="Similarity metric")
    min_similarity: Optional[float] = Field(default=None, ge=0, le=1, description="Minimum similarity threshold")
    max_distance: Optional[float] = Field(default=None, ge=0, description="Maximum distance threshold")
    
    model_config = ConfigDict(extra='forbid')


class SimilaritySearchResponse(BaseModel):
    """Similarity search response model."""
    
    results: List[Dict[str, Any]] = Field(description="Search results")
    total_count: int = Field(description="Total number of results")
    query_info: Dict[str, Any] = Field(description="Query information")
    
    model_config = ConfigDict(extra='forbid')


class SystemHealthResponse(BaseModel):
    """System health response model."""
    
    status: str = Field(description="Overall system status")
    components: Dict[str, Any] = Field(description="Component health status")
    timestamp: str = Field(description="Health check timestamp")
    
    model_config = ConfigDict(extra='forbid')


class TaskInfo(BaseModel):
    """Task information model."""
    
    task_id: str
    status: TaskStatus
    progress: float = 0.0
    message: str = ""
    result: Optional[ProcessingResultResponse] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    estimated_completion: Optional[datetime] = None
    
    model_config = ConfigDict(extra='forbid')


# Global state
app = FastAPI(
    title="Quantum Audio Processing API",
    description="Production-ready quantum audio processing system with real-time capabilities",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://quantum-audio-frontend.com"  # Production domain
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gzip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Global variables
quantum_service: Optional[QuantumAudioProcessingService] = None
feature_store: Optional[QuantumFeatureStore] = None
error_healing_engine: Optional[ErrorHealingEngine] = None
active_tasks: Dict[str, TaskInfo] = {}
websocket_connections: Dict[str, List[WebSocket]] = {}

# Security
security = HTTPBearer(auto_error=False)


# Dependency injection
async def get_quantum_service() -> QuantumAudioProcessingService:
    """Get quantum audio processing service."""
    if quantum_service is None:
        raise HTTPException(
            status_code=503,
            detail="Quantum audio service not initialized"
        )
    return quantum_service


async def get_feature_store() -> QuantumFeatureStore:
    """Get feature store."""
    if feature_store is None:
        raise HTTPException(
            status_code=503,
            detail="Feature store not initialized"
        )
    return feature_store


async def get_error_healing_engine() -> ErrorHealingEngine:
    """Get error healing engine."""
    if error_healing_engine is None:
        raise HTTPException(
            status_code=503,
            detail="Error healing engine not initialized"
        )
    return error_healing_engine


# Authentication (optional)
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current user from JWT token."""
    if not credentials:
        return None  # Allow anonymous access for demo
    
    # Implement JWT validation here
    # For now, return a default user
    return {"user_id": "demo_user", "role": "user"}


# Utility functions
def validate_audio_file(file: UploadFile) -> None:
    """Validate uploaded audio file."""
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename provided"
        )
    
    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in SUPPORTED_AUDIO_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Supported formats: {', '.join(SUPPORTED_AUDIO_FORMATS)}"
        )
    
    # Check file size (if available)
    if hasattr(file, 'size') and file.size and file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size: {MAX_FILE_SIZE / (1024*1024)}MB"
        )


def create_task_id() -> str:
    """Create unique task ID."""
    return str(uuid.uuid4())


async def save_uploaded_file(file: UploadFile) -> Path:
    """Save uploaded file to temporary location."""
    temp_dir = Path(tempfile.gettempdir()) / "quantum_audio"
    temp_dir.mkdir(exist_ok=True)
    
    file_path = temp_dir / f"{create_task_id()}_{file.filename}"
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return file_path


async def broadcast_task_update(task_id: str, message: Dict[str, Any]) -> None:
    """Broadcast task update to all connected WebSocket clients."""
    if task_id in websocket_connections:
        disconnected = []
        for websocket in websocket_connections[task_id]:
            try:
                await websocket.send_text(json.dumps(message))
            except Exception:
                disconnected.append(websocket)
        
        # Remove disconnected clients
        for websocket in disconnected:
            websocket_connections[task_id].remove(websocket)


async def process_audio_task(
    task_id: str,
    file_path: Path,
    options: Dict[str, Any],
    quantum_service: QuantumAudioProcessingService
) -> None:
    """Process audio file in background task."""
    try:
        # Update task status
        active_tasks[task_id].status = "processing"
        active_tasks[task_id].progress = 0.1
        active_tasks[task_id].updated_at = datetime.now(timezone.utc)
        
        await broadcast_task_update(task_id, {
            "type": "task_update",
            "data": {
                "status": "processing",
                "progress": 0.1,
                "message": "Starting audio processing..."
            }
        })
        
        # Process audio file
        result = await quantum_service.process_audio_file(
            str(file_path),
            include_spectral=options.get("include_spectral", True),
            include_bpm=options.get("include_bpm", True),
            include_embeddings=options.get("include_embeddings", True)
        )
        
        # Update progress
        active_tasks[task_id].progress = 0.8
        await broadcast_task_update(task_id, {
            "type": "task_update",
            "data": {
                "status": "processing",
                "progress": 0.8,
                "message": "Processing completed, finalizing results..."
            }
        })
        
        # Store features if requested
        if options.get("store_features", True) and result.get("success"):
            try:
                if "embeddings" in result and "vector" in result["embeddings"]:
                    await feature_store.store_feature(
                        result["embeddings"]["vector"],
                        feature_type="embedding",
                        metadata={
                            "source_file": file_path.name,
                            "processing_task_id": task_id,
                            "processing_time_ms": result.get("processing_time_ms", 0)
                        }
                    )
            except Exception as e:
                logging.warning(f"Failed to store features: {e}")
        
        # Update task with results
        active_tasks[task_id].status = "completed"
        active_tasks[task_id].progress = 1.0
        active_tasks[task_id].result = ProcessingResultResponse(**result)
        active_tasks[task_id].updated_at = datetime.now(timezone.utc)
        
        await broadcast_task_update(task_id, {
            "type": "task_update",
            "data": {
                "status": "completed",
                "progress": 1.0,
                "result": result
            }
        })
        
    except Exception as e:
        # Handle processing error
        error_message = str(e)
        logging.error(f"Task {task_id} failed: {error_message}")
        
        active_tasks[task_id].status = "failed"
        active_tasks[task_id].error = error_message
        active_tasks[task_id].updated_at = datetime.now(timezone.utc)
        
        await broadcast_task_update(task_id, {
            "type": "task_update",
            "data": {
                "status": "failed",
                "error": error_message
            }
        })
    
    finally:
        # Cleanup temporary file
        try:
            if file_path.exists():
                file_path.unlink()
        except Exception as e:
            logging.warning(f"Failed to cleanup temporary file {file_path}: {e}")


# API Endpoints

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    global quantum_service, feature_store, error_healing_engine
    
    try:
        # Initialize quantum audio service
        config = ServiceConfig(
            audio={'sample_rate': 22050, 'normalize_audio': True},
            performance={'max_workers': 4, 'enable_profiling': True}
        )
        
        quantum_service = QuantumAudioProcessingService(config=config)
        await quantum_service.initialize()
        
        # Initialize feature store
        storage = SQLiteFeatureStorage(Path("data/features.db"))
        vector_index = FAISSVectorIndex(
            dimension=512,
            index_type='faiss_flat',
            metric='cosine'
        )
        
        feature_store = QuantumFeatureStore(
            storage_backend=storage,
            vector_index=vector_index,
            auto_build_index=True
        )
        await feature_store.initialize()
        
        # Initialize error healing engine
        error_healing_engine = ErrorHealingEngine()
        
        logging.info("Quantum Audio API initialized successfully")
        
    except Exception as e:
        logging.error(f"Failed to initialize services: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    global quantum_service, feature_store, error_healing_engine
    
    try:
        if quantum_service:
            await quantum_service.shutdown()
        if feature_store:
            await feature_store.shutdown()
        if error_healing_engine:
            await error_healing_engine.shutdown()
        
        logging.info("Quantum Audio API shutdown completed")
        
    except Exception as e:
        logging.error(f"Error during shutdown: {e}")


@app.get("/", response_model=Dict[str, Any])
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Quantum Audio Processing API",
        "version": "2.0.0",
        "status": "running",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "process": "/api/v1/process",
            "status": "/api/v1/process/{task_id}",
            "search": "/api/v1/search/similar",
            "features": "/api/v1/features",
            "websocket": "/ws/{task_id}"
        }
    }


@app.get("/health", response_model=SystemHealthResponse)
async def health_check(
    quantum_service: QuantumAudioProcessingService = Depends(get_quantum_service),
    feature_store: QuantumFeatureStore = Depends(get_feature_store)
):
    """System health check endpoint."""
    try:
        # Check quantum service health
        quantum_health = await quantum_service.get_health_check()
        
        # Check feature store health
        feature_store_stats = await feature_store.get_feature_store_stats()
        
        # Determine overall status
        overall_status = "healthy"
        if quantum_health.get("status") != "healthy":
            overall_status = "degraded"
        
        return SystemHealthResponse(
            status=overall_status,
            components={
                "quantum_service": quantum_health,
                "feature_store": feature_store_stats,
                "api_server": {
                    "status": "healthy",
                    "active_tasks": len(active_tasks),
                    "websocket_connections": sum(len(conns) for conns in websocket_connections.values())
                }
            },
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logging.error(f"Health check failed: {e}")
        return SystemHealthResponse(
            status="unhealthy",
            components={
                "error": str(e)
            },
            timestamp=datetime.now(timezone.utc).isoformat()
        )


@app.post("/api/v1/process", response_model=AudioProcessingResponse)
async def process_audio(
    file: UploadFile = File(...),
    include_spectral: bool = Query(default=True, description="Include spectral analysis"),
    include_bpm: bool = Query(default=True, description="Include BPM detection"),
    include_embeddings: bool = Query(default=True, description="Include embedding extraction"),
    store_features: bool = Query(default=True, description="Store features in feature store"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    quantum_service: QuantumAudioProcessingService = Depends(get_quantum_service)
):
    """Process audio file endpoint."""
    try:
        # Validate file
        validate_audio_file(file)
        
        # Create task
        task_id = create_task_id()
        task_info = TaskInfo(
            task_id=task_id,
            status="pending",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        active_tasks[task_id] = task_info
        
        # Save uploaded file
        file_path = await save_uploaded_file(file)
        
        # Prepare processing options
        options = {
            "include_spectral": include_spectral,
            "include_bpm": include_bpm,
            "include_embeddings": include_embeddings,
            "store_features": store_features
        }
        
        # Start background processing
        background_tasks.add_task(
            process_audio_task,
            task_id,
            file_path,
            options,
            quantum_service
        )
        
        # Return response
        return AudioProcessingResponse(
            task_id=task_id,
            status="pending",
            message="Audio processing task created",
            estimated_time_seconds=60,  # Rough estimate
            websocket_url=f"/ws/{task_id}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Failed to create processing task: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create processing task: {str(e)}"
        )


@app.get("/api/v1/process/{task_id}", response_model=TaskInfo)
async def get_processing_status(
    task_id: str = APIPath(..., description="Task ID")
):
    """Get processing task status."""
    if task_id not in active_tasks:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )
    
    return active_tasks[task_id]


@app.post("/api/v1/search/similar", response_model=SimilaritySearchResponse)
async def search_similar(
    request: SimilaritySearchRequest,
    feature_store: QuantumFeatureStore = Depends(get_feature_store)
):
    """Search for similar audio features."""
    try:
        # Convert query vector to numpy array
        import numpy as np
        query_vector = np.array(request.query_vector, dtype=np.float64)
        
        # Validate vector
        if query_vector.size == 0:
            raise HTTPException(
                status_code=400,
                detail="Query vector cannot be empty"
            )
        
        # Normalize vector for cosine similarity
        if request.similarity_metric == "cosine":
            norm = np.linalg.norm(query_vector)
            if norm > 0:
                query_vector = query_vector / norm
        
        # Perform search
        search_query = {
            "query_vector": query_vector,
            "k": request.k,
            "similarity_metric": request.similarity_metric,
            "min_similarity": request.min_similarity,
            "max_distance": request.max_distance
        }
        
        results = await feature_store.search_similar(search_query)
        
        # Convert results to response format
        response_results = []
        for result in results:
            response_results.append({
                "feature_id": result.feature_id,
                "similarity_score": result.similarity_score,
                "distance": result.distance,
                "metadata": result.metadata.to_dict() if result.metadata else None
            })
        
        return SimilaritySearchResponse(
            results=response_results,
            total_count=len(response_results),
            query_info={
                "vector_dimension": len(query_vector),
                "similarity_metric": request.similarity_metric,
                "k": request.k,
                "min_similarity": request.min_similarity,
                "max_distance": request.max_distance
            }
        )
        
    except Exception as e:
        logging.error(f"Similarity search failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Similarity search failed: {str(e)}"
        )


@app.get("/api/v1/features", response_model=Dict[str, Any])
async def list_features(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    feature_type: Optional[str] = Query(default=None),
    feature_store: QuantumFeatureStore = Depends(get_feature_store)
):
    """List stored features."""
    try:
        # Get features from storage
        features = await feature_store.storage_backend.list_features(
            limit=limit,
            offset=offset,
            feature_type=feature_type
        )
        
        # Get storage stats
        stats = await feature_store.get_feature_store_stats()
        
        return {
            "features": [feature.to_dict() for feature in features],
            "pagination": {
                "limit": limit,
                "offset": offset,
                "total": stats.get("total_features", 0)
            },
            "stats": stats
        }
        
    except Exception as e:
        logging.error(f"Failed to list features: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list features: {str(e)}"
        )


@app.get("/api/v1/features/stats", response_model=Dict[str, Any])
async def get_feature_store_stats(
    feature_store: QuantumFeatureStore = Depends(get_feature_store)
):
    """Get feature store statistics."""
    try:
        return await feature_store.get_feature_store_stats()
    except Exception as e:
        logging.error(f"Failed to get feature store stats: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get feature store stats: {str(e)}"
        )


# ZKAEDI PRIME: Web3 KMS Key Delivery Endpoint
import os
from dotenv import load_dotenv

@app.get("/api/v1/zk3d/enclave-key", response_model=Dict[str, str])
async def get_enclave_key():
    """Returns the AES-GCM Enclave Key for Unreal Engine decryption."""
    # Ensure environment variables are loaded
    load_dotenv()
    
    # In a real environment, this might trigger a Web3 read to a KMS contract.
    # For now, it pulls the PRIVATE_KEY or a designated 32-byte hash to act as the Enclave Key.
    private_key = os.getenv("PRIVATE_KEY", "0x9bbdcba17e3ee6b206d117f564bf0522107f173b3b27729b5ef92669fc2e1a40")
    
    # We strip the 0x and use the first 64 hex chars (32 bytes) as the AES key.
    # We will encode it as Base64 or Hex for the Unreal Engine to consume.
    clean_hex = private_key.replace("0x", "")
    if len(clean_hex) < 64:
        clean_hex = clean_hex.zfill(64)
    else:
        clean_hex = clean_hex[:64]
        
    return {
        "status": "success",
        "key_hex": clean_hex
    }


# WebSocket endpoint
@app.websocket("/ws/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    """WebSocket endpoint for real-time task updates."""
    await websocket.accept()
    
    try:
        # Add connection to task
        if task_id not in websocket_connections:
            websocket_connections[task_id] = []
        websocket_connections[task_id].append(websocket)
        
        # Send initial connection message
        await websocket.send_text(json.dumps({
            "type": "connection",
            "data": {
                "task_id": task_id,
                "status": "connected",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }))
        
        # Send current task status if exists
        if task_id in active_tasks:
            task_info = active_tasks[task_id]
            await websocket.send_text(json.dumps({
                "type": "task_update",
                "data": {
                    "status": task_info.status,
                    "progress": task_info.progress,
                    "message": task_info.message,
                    "result": task_info.result.model_dump() if task_info.result else None,
                    "error": task_info.error
                }
            }))
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for messages (with timeout for heartbeat)
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=WEBSOCKET_HEARTBEAT_INTERVAL
                )
                
                # Handle incoming message
                message = json.loads(data)
                if message.get("type") == "ping":
                    await websocket.send_text(json.dumps({
                        "type": "pong",
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    }))
                    
            except asyncio.TimeoutError:
                # Send heartbeat
                await websocket.send_text(json.dumps({
                    "type": "heartbeat",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }))
                
    except WebSocketDisconnect:
        logging.info(f"WebSocket disconnected for task {task_id}")
    except Exception as e:
        logging.error(f"WebSocket error for task {task_id}: {e}")
    finally:
        # Remove connection
        if task_id in websocket_connections:
            websocket_connections[task_id] = [
                conn for conn in websocket_connections[task_id] 
                if conn != websocket
            ]
            if not websocket_connections[task_id]:
                del websocket_connections[task_id]


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    logging.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if app.debug else "An unexpected error occurred",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )


# Main entry point
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Quantum Audio Processing API")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    parser.add_argument("--workers", type=int, default=1, help="Number of workers")
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Run server
    uvicorn.run(
        "api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        workers=args.workers if args.workers > 1 else None,
        log_level="info"
    ) 