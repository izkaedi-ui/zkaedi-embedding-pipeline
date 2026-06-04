"""
Quantum-Precision Feature Store & Vector Indexing Layer
======================================================

Production-ready feature store and vector indexing system with comprehensive
error management, quantum-precision validation, and scalable similarity search.

Author: Audio AI Engineering Team
Version: 2.0.0
"""

import asyncio
import hashlib
import json
import logging
import pickle
import sqlite3
import threading
import time
import uuid
import warnings
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum, auto
from functools import lru_cache, wraps
from pathlib import Path
from typing import (Any, Awaitable, Callable, Dict, Generic, List, Literal,
                    NamedTuple, Optional, Protocol, Set, Tuple, TypeVar, Union)

import aiofiles
import aiosqlite
import annoy
import faiss
import h5py
import numpy as np
import numpy.typing as npt
import pandas as pd
import psutil
import redis.asyncio as redis
from anyio import to_thread
from pydantic import BaseModel, Field, validator
from pydantic.config import ConfigDict
from sklearn.metrics.pairwise import cosine_similarity, euclidean_distances

# Type definitions for quantum precision
FloatArray = npt.NDArray[np.floating]
EmbeddingVector = npt.NDArray[np.floating]
FeatureVector = npt.NDArray[np.floating]
SimilarityMatrix = npt.NDArray[np.floating]

T = TypeVar('T')
IndexType = TypeVar('IndexType')

# Constants
EPSILON_TOLERANCE = 1e-12
DEFAULT_VECTOR_DIMENSION = 512
MAX_VECTOR_DIMENSION = 2048
MIN_VECTOR_DIMENSION = 1
DEFAULT_INDEX_BATCH_SIZE = 1000
MAX_SEARCH_RESULTS = 10000
INDEX_BUILD_TOLERANCE = 1e-8
FEATURE_STORE_VERSION = "2.0.0"


class FeatureType(Enum):
    """Types of features that can be stored."""
    
    EMBEDDING = "embedding"
    SPECTRAL = "spectral"
    TEMPORAL = "temporal"
    MFCC = "mfcc"
    CHROMA = "chroma"
    SPECTRAL_CONTRAST = "spectral_contrast"
    TONNETZ = "tonnetz"
    RAW_AUDIO = "raw_audio"
    CUSTOM = "custom"


class IndexingMethod(Enum):
    """Available vector indexing methods."""
    
    FAISS_FLAT = "faiss_flat"           # Exact search, high accuracy
    FAISS_IVF = "faiss_ivf"            # Inverted file, good balance
    FAISS_HNSW = "faiss_hnsw"          # Hierarchical NSW, fast approximate
    ANNOY = "annoy"                     # Spotify's Annoy, memory efficient
    BRUTE_FORCE = "brute_force"        # Simple brute force search
    LSH = "lsh"                        # Locality Sensitive Hashing


class SimilarityMetric(Enum):
    """Similarity metrics for vector search."""
    
    COSINE = "cosine"
    EUCLIDEAN = "euclidean"
    DOT_PRODUCT = "dot_product"
    MANHATTAN = "manhattan"
    HAMMING = "hamming"


class StorageBackend(Enum):
    """Storage backends for feature persistence."""
    
    SQLITE = "sqlite"
    HDF5 = "hdf5"
    REDIS = "redis"
    PARQUET = "parquet"
    PICKLE = "pickle"


@dataclass
class FeatureMetadata:
    """Comprehensive metadata for stored features."""
    
    feature_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    feature_type: FeatureType = FeatureType.EMBEDDING
    source_file: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None
    
    # Audio source metadata
    audio_duration: Optional[float] = None
    sample_rate: Optional[int] = None
    audio_format: Optional[str] = None
    audio_checksum: Optional[str] = None
    
    # Processing metadata
    extraction_method: Optional[str] = None
    processing_version: str = FEATURE_STORE_VERSION
    processing_config: Dict[str, Any] = field(default_factory=dict)
    
    # Feature properties
    vector_dimension: Optional[int] = None
    normalization_applied: bool = False
    normalization_method: Optional[str] = None
    quality_score: Optional[float] = None
    
    # Custom metadata
    tags: List[str] = field(default_factory=list)
    custom_attributes: Dict[str, Any] = field(default_factory=dict)
    
    # Compatibility fields for tests
    duration: Optional[float] = None
    additional_info: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self) -> None:
        # Map values if only one is provided
        if self.duration is not None:
            self.audio_duration = self.duration
        elif self.audio_duration is not None:
            self.duration = self.audio_duration
            
        if self.additional_info:
            self.custom_attributes = self.additional_info
        elif self.custom_attributes:
            self.additional_info = self.custom_attributes
            
        # Validation checks
        if self.duration is not None and self.duration <= 0:
            raise ValueError("duration must be positive")
            
        if self.sample_rate is not None and self.sample_rate <= 0:
            raise ValueError("sample_rate must be positive")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat() if self.updated_at else None
        data['feature_type'] = self.feature_type.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FeatureMetadata':
        """Create from dictionary."""
        # Convert datetime strings back to datetime objects
        if 'created_at' in data:
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        if 'updated_at' in data and data['updated_at']:
            data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        
        # Convert feature type
        if 'feature_type' in data:
            data['feature_type'] = FeatureType(data['feature_type'])
        
        return cls(**data)


@dataclass
class SearchQuery:
    """Vector similarity search query specification."""
    
    query_vector: Optional[EmbeddingVector] = None
    k: int = 10
    similarity_metric: SimilarityMetric = SimilarityMetric.COSINE
    min_similarity: Optional[float] = None
    max_distance: Optional[float] = None
    
    # Filtering criteria
    feature_types: Optional[List[FeatureType]] = None
    tags: Optional[List[str]] = None
    date_range: Optional[Tuple[datetime, datetime]] = None
    source_files: Optional[List[str]] = None
    
    # Search parameters
    search_tolerance: float = EPSILON_TOLERANCE
    include_metadata: bool = True
    include_scores: bool = True
    
    # Compatibility fields for tests
    vector: Optional[EmbeddingVector] = None
    top_k: Optional[int] = None
    similarity_threshold: Optional[float] = None
    feature_type: Optional[FeatureType] = None
    filters: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self) -> None:
        if self.vector is not None:
            self.query_vector = self.vector
        elif self.query_vector is not None:
            self.vector = self.query_vector
            
        if self.top_k is not None:
            self.k = self.top_k
        else:
            self.top_k = self.k
            
        if self.similarity_threshold is not None:
            self.min_similarity = self.similarity_threshold
        elif self.min_similarity is not None:
            self.similarity_threshold = self.min_similarity
            
        # Validation checks
        if self.k <= 0 or self.k > MAX_SEARCH_RESULTS:
            raise ValueError(f"k must be between 1 and {MAX_SEARCH_RESULTS}")
            
        if self.similarity_threshold is not None and not (0.0 <= self.similarity_threshold <= 1.0):
            raise ValueError("similarity_threshold must be between 0 and 1")

    def validate(self) -> None:
        """Validate search query parameters."""
        if not isinstance(self.query_vector, np.ndarray):
            raise ValueError("Query vector must be numpy array")
        
        if not np.all(np.isfinite(self.query_vector)):
            raise ValueError("Query vector contains non-finite values")
        
        if self.k <= 0 or self.k > MAX_SEARCH_RESULTS:
            raise ValueError(f"k must be between 1 and {MAX_SEARCH_RESULTS}")
        
        if self.min_similarity is not None and not (0.0 <= self.min_similarity <= 1.0):
            raise ValueError("min_similarity must be between 0 and 1")
        
        if self.max_distance is not None and self.max_distance < 0:
            raise ValueError("max_distance must be non-negative")


@dataclass
class SearchResult:
    """Vector similarity search result."""
    
    feature_id: str
    similarity_score: float
    distance: float = 0.0
    metadata: Optional[FeatureMetadata] = None
    feature_vector: Optional[EmbeddingVector] = None
    
    # Compatibility fields for tests
    vector: Optional[EmbeddingVector] = None
    rank: Optional[int] = None
    
    def __post_init__(self) -> None:
        if self.vector is not None:
            self.feature_vector = self.vector
        elif self.feature_vector is not None:
            self.vector = self.feature_vector

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        data = {
            'feature_id': self.feature_id,
            'similarity_score': self.similarity_score,
            'distance': self.distance
        }
        
        if self.metadata:
            data['metadata'] = self.metadata.to_dict()
        
        if self.feature_vector is not None:
            data['feature_vector'] = self.feature_vector.tolist()
        
        return data
        
        return data


class QuantumFeatureStoreError(Exception):
    """Base exception for feature store operations."""
    
    def __init__(self, message: str, error_code: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}


class VectorIndexError(QuantumFeatureStoreError):
    """Error in vector indexing operations."""
    pass


class FeatureStorageError(QuantumFeatureStoreError):
    """Error in feature storage operations."""
    pass


# Alias for compatibility with tests
FeatureStoreError = QuantumFeatureStoreError


# Storage backend protocols
@abstractmethod
class FeatureStorageProtocol(Protocol):
    """Protocol for feature storage backends."""
    
    async def store_feature(
        self,
        feature_vector: FeatureVector,
        metadata: FeatureMetadata
    ) -> str:
        """Store feature vector with metadata."""
        ...
    
    async def retrieve_feature(
        self,
        feature_id: str,
        include_vector: bool = True
    ) -> Tuple[Optional[FeatureVector], Optional[FeatureMetadata]]:
        """Retrieve feature vector and metadata."""
        ...
    
    async def delete_feature(self, feature_id: str) -> bool:
        """Delete feature by ID."""
        ...
    
    async def list_features(
        self,
        limit: int = 1000,
        offset: int = 0,
        feature_type: Optional[FeatureType] = None
    ) -> List[FeatureMetadata]:
        """List stored features with pagination."""
        ...
    
    async def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        ...


@abstractmethod
class VectorIndexProtocol(Protocol):
    """Protocol for vector indexing backends."""
    
    async def build_index(
        self,
        vectors: np.ndarray,
        vector_ids: List[str],
        **kwargs
    ) -> None:
        """Build vector index from vectors."""
        ...
    
    async def add_vectors(
        self,
        vectors: np.ndarray,
        vector_ids: List[str]
    ) -> None:
        """Add vectors to existing index."""
        ...
    
    async def search(
        self,
        query_vector: EmbeddingVector,
        k: int = 10,
        **kwargs
    ) -> Tuple[List[str], np.ndarray, np.ndarray]:
        """Search for similar vectors."""
        ...
    
    async def remove_vectors(self, vector_ids: List[str]) -> None:
        """Remove vectors from index."""
        ...
    
    async def save_index(self, path: Path) -> None:
        """Save index to disk."""
        ...
    
    async def load_index(self, path: Path) -> None:
        """Load index from disk."""
        ...


# Storage backend implementations
class SQLiteFeatureStorage:
    """SQLite-based feature storage with quantum precision validation."""
    
    def __init__(self, db_path: Union[str, Path], max_connections: int = 10):
        self.db_path = Path(db_path)
        self.max_connections = max_connections
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._initialized = False
        self.connection = None
    
    async def initialize(self) -> None:
        """Initialize database schema."""
        if self._initialized:
            return
        
        try:
            async with aiosqlite.connect(str(self.db_path)) as db:
                self.connection = db
                # Create features table
                await db.execute("""
                    CREATE TABLE IF NOT EXISTS features (
                        feature_id TEXT PRIMARY KEY,
                        feature_type TEXT NOT NULL,
                        vector_data BLOB NOT NULL,
                        vector_dimension INTEGER NOT NULL,
                        metadata_json TEXT NOT NULL,
                        source_file TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP,
                        audio_duration REAL,
                        sample_rate INTEGER,
                        quality_score REAL,
                        tags TEXT,
                        checksum TEXT NOT NULL
                    )
                """)
                
                # Create indexes for efficient querying
                await db.execute("""
                    CREATE INDEX IF NOT EXISTS idx_feature_type 
                    ON features(feature_type)
                """)
                
                await db.execute("""
                    CREATE INDEX IF NOT EXISTS idx_source_file 
                    ON features(source_file)
                """)
                
                await db.execute("""
                    CREATE INDEX IF NOT EXISTS idx_created_at 
                    ON features(created_at)
                """)
                
                await db.execute("""
                    CREATE INDEX IF NOT EXISTS idx_tags 
                    ON features(tags)
                """)
                
                await db.commit()
            
            self._initialized = True
            self.logger.info(f"SQLite feature storage initialized: {self.db_path}")
            
        except Exception as e:
            raise FeatureStorageError(
                f"Failed to initialize SQLite storage: {str(e)}",
                "STORAGE_INIT_ERROR",
                {"db_path": str(self.db_path)}
            )
    
    def _compute_vector_checksum(self, vector: FeatureVector) -> str:
        """Compute checksum for vector integrity validation."""
        return hashlib.sha256(vector.tobytes()).hexdigest()
    
    async def store_feature(
        self,
        feature_vector: FeatureVector,
        metadata: FeatureMetadata,
        feature_type: Optional[FeatureType] = None
    ) -> str:
        """Store feature vector with metadata."""
        if not self._initialized:
            await self.initialize()
        
        try:
            # Validate vector
            if not isinstance(feature_vector, np.ndarray):
                raise ValueError("Feature vector must be numpy array")
            
            if not np.all(np.isfinite(feature_vector)):
                raise ValueError("Feature vector contains non-finite values")
            
            # Update metadata
            metadata.vector_dimension = feature_vector.shape[0] if feature_vector.ndim == 1 else feature_vector.shape[1]
            metadata.updated_at = datetime.now(timezone.utc)
            
            # Compute checksum
            checksum = self._compute_vector_checksum(feature_vector)
            
            # Serialize vector
            vector_bytes = pickle.dumps(feature_vector)
            metadata_json = json.dumps(metadata.to_dict())
            tags_str = ','.join(metadata.tags) if metadata.tags else None
            
            async with aiosqlite.connect(str(self.db_path)) as db:
                await db.execute("""
                    INSERT OR REPLACE INTO features (
                        feature_id, feature_type, vector_data, vector_dimension,
                        metadata_json, source_file, created_at, updated_at,
                        audio_duration, sample_rate, quality_score, tags, checksum
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    metadata.feature_id,
                    metadata.feature_type.value,
                    vector_bytes,
                    metadata.vector_dimension,
                    metadata_json,
                    metadata.source_file,
                    metadata.created_at.isoformat(),
                    metadata.updated_at.isoformat(),
                    metadata.audio_duration,
                    metadata.sample_rate,
                    metadata.quality_score,
                    tags_str,
                    checksum
                ))
                
                await db.commit()
            
            self.logger.debug(f"Stored feature: {metadata.feature_id}")
            return metadata.feature_id
            
        except Exception as e:
            self.logger.error(f"Failed to store feature: {str(e)}")
            raise FeatureStorageError(
                f"Feature storage failed: {str(e)}",
                "STORE_ERROR",
                {"feature_id": metadata.feature_id}
            )
    
    async def retrieve_feature(
        self,
        feature_id: str,
        include_vector: bool = True
    ) -> Tuple[Optional[FeatureVector], Optional[FeatureMetadata]]:
        """Retrieve feature vector and metadata."""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with aiosqlite.connect(str(self.db_path)) as db:
                # Set row factory for dict access
                db.row_factory = aiosqlite.Row
                
                cursor = await db.execute("""
                    SELECT * FROM features WHERE feature_id = ?
                """, (feature_id,))
                
                row = await cursor.fetchone()
                if not row:
                    return None, None
                
                # Deserialize metadata
                metadata_dict = json.loads(row['metadata_json'])
                metadata = FeatureMetadata.from_dict(metadata_dict)
                
                # Deserialize vector if requested
                vector = None
                if include_vector:
                    vector_bytes = row['vector_data']
                    vector = pickle.loads(vector_bytes)
                    
                    # Validate vector integrity
                    expected_checksum = row['checksum']
                    actual_checksum = self._compute_vector_checksum(vector)
                    
                    if expected_checksum != actual_checksum:
                        raise FeatureStorageError(
                            f"Vector checksum mismatch for {feature_id}",
                            "INTEGRITY_ERROR",
                            {"expected": expected_checksum, "actual": actual_checksum}
                        )
                    
                    # Validate quantum precision
                    if not np.all(np.isfinite(vector)):
                        raise FeatureStorageError(
                            f"Retrieved vector contains non-finite values: {feature_id}",
                            "QUANTUM_PRECISION_ERROR"
                        )
                
                return vector, metadata
                
        except Exception as e:
            if isinstance(e, QuantumFeatureStoreError):
                raise
            
            self.logger.error(f"Failed to retrieve feature {feature_id}: {str(e)}")
            raise FeatureStorageError(
                f"Feature retrieval failed: {str(e)}",
                "RETRIEVE_ERROR",
                {"feature_id": feature_id}
            )
            
    async def get_feature(
        self,
        feature_id: str
    ) -> Tuple[FeatureVector, FeatureMetadata]:
        """Get feature by ID, raising FeatureStoreError if not found."""
        vector, metadata = await self.retrieve_feature(feature_id, include_vector=True)
        if vector is None and metadata is None:
            raise FeatureStoreError(
                f"Feature not found: {feature_id}",
                "NOT_FOUND",
                {"feature_id": feature_id}
            )
        return vector, metadata
    
    async def delete_feature(self, feature_id: str) -> bool:
        """Delete feature by ID, raising FeatureStoreError if not found."""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with aiosqlite.connect(str(self.db_path)) as db:
                cursor = await db.execute("""
                    DELETE FROM features WHERE feature_id = ?
                """, (feature_id,))
                
                await db.commit()
                
                deleted = cursor.rowcount > 0
                if not deleted:
                    raise FeatureStoreError(
                        f"Feature not found for deletion: {feature_id}",
                        "NOT_FOUND",
                        {"feature_id": feature_id}
                    )
                
                self.logger.debug(f"Deleted feature: {feature_id}")
                return True
                
        except Exception as e:
            if isinstance(e, QuantumFeatureStoreError):
                raise
            self.logger.error(f"Failed to delete feature {feature_id}: {str(e)}")
            raise FeatureStorageError(
                f"Feature deletion failed: {str(e)}",
                "DELETE_ERROR",
                {"feature_id": feature_id}
            )
     
    async def list_features(
        self,
        limit: int = 1000,
        offset: int = 0,
        feature_type: Optional[FeatureType] = None
    ) -> List[Tuple[str, FeatureMetadata]]:
        """List stored features with pagination."""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with aiosqlite.connect(str(self.db_path)) as db:
                db.row_factory = aiosqlite.Row
                
                # Build query
                query = "SELECT metadata_json FROM features"
                params = []
                
                if feature_type:
                    query += " WHERE feature_type = ?"
                    params.append(feature_type.value)
                
                query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
                params.extend([limit, offset])
                
                cursor = await db.execute(query, params)
                rows = await cursor.fetchall()
                
                # Deserialize metadata
                features = []
                for row in rows:
                    metadata_dict = json.loads(row['metadata_json'])
                    metadata = FeatureMetadata.from_dict(metadata_dict)
                    features.append((metadata.feature_id, metadata))
                
                return features
                
        except Exception as e:
            self.logger.error(f"Failed to list features: {str(e)}")
            raise FeatureStorageError(
                f"Feature listing failed: {str(e)}",
                "LIST_ERROR"
            )
    
    async def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with aiosqlite.connect(str(self.db_path)) as db:
                # Total count
                cursor = await db.execute("SELECT COUNT(*) FROM features")
                total_count = (await cursor.fetchone())[0]
                
                # Count by type
                cursor = await db.execute("""
                    SELECT feature_type, COUNT(*) FROM features 
                    GROUP BY feature_type
                """)
                type_counts = dict(await cursor.fetchall())
                
                # Storage size
                db_size_bytes = self.db_path.stat().st_size if self.db_path.exists() else 0
                
                # Average vector dimension
                cursor = await db.execute("""
                    SELECT AVG(vector_dimension) FROM features
                """)
                avg_dimension = (await cursor.fetchone())[0] or 0
                
                return {
                    'total_features': total_count,
                    'features_by_type': type_counts,
                    'storage_size_mb': db_size_bytes / (1024 * 1024),
                    'average_vector_dimension': avg_dimension,
                    'database_path': str(self.db_path)
                }
                
        except Exception as e:
            self.logger.error(f"Failed to get storage stats: {str(e)}")
            raise FeatureStorageError(
                f"Storage stats failed: {str(e)}",
                "STATS_ERROR"
            )


# Vector index implementations
class FAISSVectorIndex:
    """FAISS-based vector index with quantum precision validation."""
    
    def __init__(
        self,
        dimension: int,
        index_type: IndexingMethod = IndexingMethod.FAISS_FLAT,
        metric: SimilarityMetric = SimilarityMetric.COSINE,
        index_path: Optional[Union[str, Path]] = None,
        **kwargs
    ):
        self.dimension = dimension
        self.index_type = index_type
        self.metric = metric
        self.index_path = Path(index_path) if index_path else None
        self.kwargs = kwargs
        
        self.index: Optional[faiss.Index] = None
        self.vector_ids: List[str] = []
        self.id_to_index: Dict[str, int] = {}
        
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._initialized = False
        self._lock = threading.Lock()
        
    async def initialize(self) -> None:
        """Initialize the vector index."""
        if self._initialized:
            return
        with self._lock:
            self.index = self._create_index()
            self._initialized = True
    
    def _create_index(self) -> faiss.Index:
        """Create FAISS index based on configuration."""
        if self.index_type == IndexingMethod.FAISS_FLAT:
            if self.metric == SimilarityMetric.COSINE:
                # For cosine similarity, use inner product with normalized vectors
                index = faiss.IndexFlatIP(self.dimension)
            elif self.metric == SimilarityMetric.EUCLIDEAN:
                index = faiss.IndexFlatL2(self.dimension)
            else:
                raise VectorIndexError(
                    f"Metric {self.metric} not supported for FAISS_FLAT",
                    "UNSUPPORTED_METRIC"
                )
        
        elif self.index_type == IndexingMethod.FAISS_IVF:
            nlist = self.kwargs.get('nlist', 100)
            
            if self.metric == SimilarityMetric.COSINE:
                quantizer = faiss.IndexFlatIP(self.dimension)
                index = faiss.IndexIVFFlat(quantizer, self.dimension, nlist)
            elif self.metric == SimilarityMetric.EUCLIDEAN:
                quantizer = faiss.IndexFlatL2(self.dimension)
                index = faiss.IndexIVFFlat(quantizer, self.dimension, nlist)
            else:
                raise VectorIndexError(
                    f"Metric {self.metric} not supported for FAISS_IVF",
                    "UNSUPPORTED_METRIC"
                )
        
        elif self.index_type == IndexingMethod.FAISS_HNSW:
            M = self.kwargs.get('M', 16)
            
            if self.metric == SimilarityMetric.COSINE:
                index = faiss.IndexHNSWFlat(self.dimension, M, faiss.METRIC_INNER_PRODUCT)
            elif self.metric == SimilarityMetric.EUCLIDEAN:
                index = faiss.IndexHNSWFlat(self.dimension, M, faiss.METRIC_L2)
            else:
                raise VectorIndexError(
                    f"Metric {self.metric} not supported for FAISS_HNSW",
                    "UNSUPPORTED_METRIC"
                )
        
        else:
            raise VectorIndexError(
                f"Index type {self.index_type} not implemented",
                "UNSUPPORTED_INDEX_TYPE"
            )
        
        return index
    
    def _normalize_vectors(self, vectors: np.ndarray) -> np.ndarray:
        """Normalize vectors for cosine similarity."""
        if self.metric == SimilarityMetric.COSINE:
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            # Avoid division by zero
            norms = np.where(norms > EPSILON_TOLERANCE, norms, 1.0)
            return vectors / norms
        return vectors
    
    def _validate_vectors(self, vectors: np.ndarray) -> None:
        """Validate vectors with quantum precision checks."""
        if not isinstance(vectors, np.ndarray):
            raise VectorIndexError(
                "Vectors must be numpy array",
                "INVALID_VECTOR_TYPE"
            )
        
        if vectors.ndim != 2:
            raise VectorIndexError(
                f"Vectors must be 2D array, got shape {vectors.shape}",
                "INVALID_VECTOR_DIMENSIONS"
            )
        
        if vectors.shape[1] != self.dimension:
            raise VectorIndexError(
                f"Vector dimension {vectors.shape[1]} doesn't match index dimension {self.dimension}",
                "DIMENSION_MISMATCH"
            )
        
        if not np.all(np.isfinite(vectors)):
            raise VectorIndexError(
                "Vectors contain non-finite values",
                "NON_FINITE_VECTORS"
            )
    
    async def build_index(
        self,
        vectors: np.ndarray,
        vector_ids: List[str],
        **kwargs
    ) -> None:
        """Build vector index from vectors."""
        def _build_sync():
            with self._lock:
                # Validate inputs
                self._validate_vectors(vectors)
                
                if len(vector_ids) != len(vectors):
                    raise VectorIndexError(
                        f"Number of IDs ({len(vector_ids)}) doesn't match number of vectors ({len(vectors)})",
                        "ID_COUNT_MISMATCH"
                    )
                
                # Create index
                self.index = self._create_index()
                
                # Normalize vectors if needed
                normalized_vectors = self._normalize_vectors(vectors.astype(np.float32))
                
                # Train index if needed (for IVF)
                if hasattr(self.index, 'train') and not self.index.is_trained:
                    self.index.train(normalized_vectors)
                
                # Add vectors
                self.index.add(normalized_vectors)
                
                # Store ID mapping
                self.vector_ids = vector_ids.copy()
                self.id_to_index = {vid: i for i, vid in enumerate(vector_ids)}
                
                self._initialized = True
                
                self.logger.info(
                    f"Built FAISS index: {len(vectors)} vectors, "
                    f"dimension={self.dimension}, type={self.index_type.value}"
                )
        
        await to_thread.run_sync(_build_sync)
    
    async def add_vectors(
        self,
        vectors: np.ndarray,
        vector_ids: List[str]
    ) -> None:
        """Add vectors to existing index."""
        def _add_sync():
            with self._lock:
                if not self._initialized or self.index is None:
                    raise VectorIndexError(
                        "Index not initialized",
                        "INDEX_NOT_INITIALIZED"
                    )
                
                # Validate inputs
                self._validate_vectors(vectors)
                
                if len(vector_ids) != len(vectors):
                    raise VectorIndexError(
                        f"Number of IDs ({len(vector_ids)}) doesn't match number of vectors ({len(vectors)})",
                        "ID_COUNT_MISMATCH"
                    )
                
                # Check for duplicate IDs
                existing_ids = set(self.vector_ids)
                new_ids = set(vector_ids)
                duplicates = existing_ids & new_ids
                
                if duplicates:
                    raise VectorIndexError(
                        f"Duplicate vector IDs: {list(duplicates)[:10]}...",
                        "DUPLICATE_IDS"
                    )
                
                # Normalize vectors if needed
                normalized_vectors = self._normalize_vectors(vectors.astype(np.float32))
                
                # Add to index
                start_index = len(self.vector_ids)
                self.index.add(normalized_vectors)
                
                # Update ID mapping
                for i, vid in enumerate(vector_ids):
                    self.vector_ids.append(vid)
                    self.id_to_index[vid] = start_index + i
                
                self.logger.debug(f"Added {len(vectors)} vectors to FAISS index")
        
        await to_thread.run_sync(_add_sync)
    
    async def search(
        self,
        query_vector: EmbeddingVector,
        k: int = 10,
        **kwargs
    ) -> Tuple[List[str], np.ndarray, np.ndarray]:
        """Search for similar vectors."""
        def _search_sync():
            with self._lock:
                if not self._initialized or self.index is None:
                    raise VectorIndexError(
                        "Index not initialized",
                        "INDEX_NOT_INITIALIZED"
                    )
                
                # Validate query vector
                if not isinstance(query_vector, np.ndarray):
                    raise VectorIndexError(
                        "Query vector must be numpy array",
                        "INVALID_QUERY_TYPE"
                    )
                
                if query_vector.shape != (self.dimension,):
                    raise VectorIndexError(
                        f"Query vector dimension {query_vector.shape} doesn't match index dimension {self.dimension}",
                        "QUERY_DIMENSION_MISMATCH"
                    )
                
                if not np.all(np.isfinite(query_vector)):
                    raise VectorIndexError(
                        "Query vector contains non-finite values",
                        "NON_FINITE_QUERY"
                    )
                
                # Normalize query vector if needed
                query_normalized = self._normalize_vectors(
                    query_vector.reshape(1, -1)
                ).astype(np.float32)
                
                # Perform search
                k_actual = min(k, len(self.vector_ids))
                if k_actual <= 0:
                    return [], np.array([]), np.array([])
                
                distances, indices = self.index.search(query_normalized, k_actual)
                
                # Convert to result format
                result_ids = []
                result_distances = distances[0]
                result_similarities = np.array([])
                
                for idx in indices[0]:
                    if 0 <= idx < len(self.vector_ids):
                        result_ids.append(self.vector_ids[idx])
                    else:
                        result_ids.append("")  # Invalid index
                
                # Convert distances to similarities based on metric
                if self.metric == SimilarityMetric.COSINE:
                    # FAISS returns inner product, convert to cosine similarity
                    result_similarities = result_distances.copy()
                elif self.metric == SimilarityMetric.EUCLIDEAN:
                    # Convert L2 distance to similarity (0-1 range)
                    max_distance = np.max(result_distances) if len(result_distances) > 0 else 1.0
                    result_similarities = 1.0 - (result_distances / (max_distance + EPSILON_TOLERANCE))
                
                return result_ids, result_similarities, result_distances
        
        return await to_thread.run_sync(_search_sync)
    
    async def remove_vectors(self, vector_ids: List[str]) -> None:
        """Remove vectors from index."""
        # FAISS doesn't support efficient removal, would need rebuild
        # For now, mark as unsupported
        raise VectorIndexError(
            "Vector removal not supported for FAISS index",
            "UNSUPPORTED_OPERATION"
        )
    
    async def save_index(self, path: Path) -> None:
        """Save index to disk."""
        def _save_sync():
            with self._lock:
                if not self._initialized or self.index is None:
                    raise VectorIndexError(
                        "Index not initialized",
                        "INDEX_NOT_INITIALIZED"
                    )
                
                # Save FAISS index
                faiss.write_index(self.index, str(path / "faiss_index.bin"))
                
                # Save metadata
                metadata = {
                    'dimension': self.dimension,
                    'index_type': self.index_type.value,
                    'metric': self.metric.value,
                    'vector_ids': self.vector_ids,
                    'id_to_index': self.id_to_index,
                    'kwargs': self.kwargs
                }
                
                with open(path / "index_metadata.json", 'w') as f:
                    json.dump(metadata, f, indent=2)
                
                self.logger.info(f"Saved FAISS index to {path}")
        
        await to_thread.run_sync(_save_sync)
    
    async def load_index(self, path: Path) -> None:
        """Load index from disk."""
        def _load_sync():
            with self._lock:
                # Load metadata
                metadata_path = path / "index_metadata.json"
                if not metadata_path.exists():
                    raise VectorIndexError(
                        f"Index metadata not found: {metadata_path}",
                        "METADATA_NOT_FOUND"
                    )
                
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                
                # Validate metadata
                if metadata['dimension'] != self.dimension:
                    raise VectorIndexError(
                        f"Dimension mismatch: expected {self.dimension}, got {metadata['dimension']}",
                        "DIMENSION_MISMATCH"
                    )
                
                # Load FAISS index
                index_path = path / "faiss_index.bin"
                if not index_path.exists():
                    raise VectorIndexError(
                        f"FAISS index file not found: {index_path}",
                        "INDEX_FILE_NOT_FOUND"
                    )
                
                self.index = faiss.read_index(str(index_path))
                
                # Restore metadata
                self.index_type = IndexingMethod(metadata['index_type'])
                self.metric = SimilarityMetric(metadata['metric'])
                self.vector_ids = metadata['vector_ids']
                self.id_to_index = metadata['id_to_index']
                self.kwargs = metadata['kwargs']
                
                self._initialized = True
                
                self.logger.info(f"Loaded FAISS index from {path}")
        
        await to_thread.run_sync(_load_sync)

    async def add_vector(self, feature_id: str, vector: np.ndarray) -> None:
        """Add a single vector to the index."""
        if vector.ndim == 1:
            vectors = vector.reshape(1, -1)
        else:
            vectors = vector
        await self.add_vectors(vectors, [feature_id])
        
    async def search_similar(self, query_vector: np.ndarray, top_k: int = 10) -> List[SearchResult]:
        """Search for similar vectors, returning SearchResult objects."""
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        result_ids, similarities, distances = await self.search(query_vector, k=top_k)
        results = []
        for fid, sim, dist in zip(result_ids, similarities, distances):
            results.append(SearchResult(feature_id=fid, similarity_score=sim, distance=dist))
        return results
        
    async def save(self) -> None:
        """Save index to index_path."""
        if not self.index_path:
            raise VectorIndexError("index_path not specified", "PATH_NOT_SPECIFIED")
        
        def _save_sync():
            with self._lock:
                if not self._initialized or self.index is None:
                    raise VectorIndexError("Index not initialized", "INDEX_NOT_INITIALIZED")
                
                # Make sure directory exists
                self.index_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Save FAISS index
                faiss.write_index(self.index, str(self.index_path))
                
                # Save metadata
                meta_path = self.index_path.with_suffix('.meta')
                metadata = {
                    'dimension': self.dimension,
                    'index_type': self.index_type.value,
                    'metric': self.metric.value,
                    'vector_ids': self.vector_ids,
                    'id_to_index': self.id_to_index,
                    'kwargs': self.kwargs
                }
                with open(meta_path, 'w') as f:
                    json.dump(metadata, f, indent=2)
                
                self.logger.info(f"Saved FAISS index to {self.index_path}")
        
        await to_thread.run_sync(_save_sync)
        
    async def load(self) -> None:
        """Load index from index_path."""
        if not self.index_path:
            raise VectorIndexError("index_path not specified", "PATH_NOT_SPECIFIED")
        
        def _load_sync():
            with self._lock:
                meta_path = self.index_path.with_suffix('.meta')
                if not meta_path.exists():
                    raise VectorIndexError(f"Index metadata not found: {meta_path}", "METADATA_NOT_FOUND")
                
                with open(meta_path, 'r') as f:
                    metadata = json.load(f)
                
                if metadata['dimension'] != self.dimension:
                    raise VectorIndexError(
                        f"Dimension mismatch: expected {self.dimension}, got {metadata['dimension']}",
                        "DIMENSION_MISMATCH"
                    )
                
                if not self.index_path.exists():
                    raise VectorIndexError(
                        f"FAISS index file not found: {self.index_path}",
                        "INDEX_FILE_NOT_FOUND"
                    )
                
                self.index = faiss.read_index(str(self.index_path))
                self.index_type = IndexingMethod(metadata['index_type'])
                self.metric = SimilarityMetric(metadata['metric'])
                self.vector_ids = metadata['vector_ids']
                self.id_to_index = metadata['id_to_index']
                self.kwargs = metadata['kwargs']
                self._initialized = True
                
                self.logger.info(f"Loaded FAISS index from {self.index_path}")
        
        await to_thread.run_sync(_load_sync)


# Main Feature Store implementation
class QuantumFeatureStore:
    """
    Comprehensive feature store with quantum precision validation,
    scalable vector indexing, and production-ready architecture.
    """
    
    def __init__(
        self,
        storage_backend: FeatureStorageProtocol,
        vector_index: Optional[VectorIndexProtocol] = None,
        default_dimension: int = DEFAULT_VECTOR_DIMENSION,
        auto_build_index: bool = True,
        index_build_threshold: int = 1000
    ):
        """
        Initialize quantum feature store.
        
        Args:
            storage_backend: Feature storage implementation
            vector_index: Vector index implementation
            default_dimension: Default vector dimension
            auto_build_index: Whether to automatically build index
            index_build_threshold: Minimum vectors for auto index build
        """
        self.storage_backend = storage_backend
        self.storage = storage_backend
        self.vector_index = vector_index
        self.default_dimension = default_dimension
        self.auto_build_index = auto_build_index
        self.index_build_threshold = index_build_threshold
        
        # State management
        self._initialized = False
        self._index_built = False
        self._feature_count = 0
        
        # Caching
        self._metadata_cache: Dict[str, FeatureMetadata] = {}
        self._cache_size = 1000
        
        # Statistics
        self.operation_stats = defaultdict(int)
        self.error_stats = defaultdict(int)
        
        # Logging
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        
        # Thread safety
        self._lock = asyncio.Lock()
    
    async def initialize(self) -> None:
        """Initialize feature store and backends."""
        if self._initialized:
            return
        
        try:
            self.logger.info("Initializing quantum feature store...")
            
            # Initialize storage backend
            if hasattr(self.storage_backend, 'initialize'):
                await self.storage_backend.initialize()
            
            # Get current feature count
            stats = await self.storage_backend.get_storage_stats()
            self._feature_count = stats.get('total_features', 0)
            
            # Auto-build index if threshold met
            if (self.auto_build_index and self.vector_index and 
                self._feature_count >= self.index_build_threshold):
                await self._build_index_from_storage()
            
            self._initialized = True
            self.logger.info(
                f"Feature store initialized: {self._feature_count} features, "
                f"index_built={self._index_built}"
            )
            
        except Exception as e:
            self.logger.error(f"Feature store initialization failed: {str(e)}")
            raise QuantumFeatureStoreError(
                f"Initialization failed: {str(e)}",
                "INIT_ERROR"
            )
    
    async def _build_index_from_storage(self) -> None:
        """Build vector index from stored features."""
        if not self.vector_index:
            return
        
        try:
            self.logger.info("Building vector index from stored features...")
            
            # Get all features
            features = await self.storage_backend.list_features(
                limit=100000  # Large limit to get all features
            )
            
            if not features:
                return
            
            # Load vectors
            vectors = []
            vector_ids = []
            
            for metadata in features:
                vector, _ = await self.storage_backend.retrieve_feature(
                    metadata.feature_id, include_vector=True
                )
                
                if vector is not None:
                    vectors.append(vector)
                    vector_ids.append(metadata.feature_id)
            
            if vectors:
                vectors_array = np.array(vectors)
                await self.vector_index.build_index(vectors_array, vector_ids)
                self._index_built = True
                
                self.logger.info(f"Built vector index with {len(vectors)} vectors")
            
        except Exception as e:
            self.logger.error(f"Index building failed: {str(e)}")
            # Don't fail initialization if index building fails
    
    async def store_feature(
        self,
        feature_vector: FeatureVector,
        metadata: Optional[FeatureMetadata] = None,
        feature_type: FeatureType = FeatureType.EMBEDDING,
        auto_update_index: bool = True
    ) -> str:
        """
        Store feature vector with comprehensive validation.
        
        Args:
            feature_vector: Feature vector to store
            metadata: Optional metadata (will be created if None)
            feature_type: Type of feature
            auto_update_index: Whether to update vector index
            
        Returns:
            Feature ID
        """
        async with self._lock:
            if not self._initialized:
                await self.initialize()
            
            try:
                # Create metadata if not provided
                if metadata is None:
                    metadata = FeatureMetadata(
                        feature_type=feature_type,
                        vector_dimension=feature_vector.shape[0] if feature_vector.ndim == 1 else feature_vector.shape[1]
                    )
                
                # Validate vector
                if not isinstance(feature_vector, np.ndarray):
                    raise ValueError("Feature vector must be numpy array")
                
                if not np.all(np.isfinite(feature_vector)):
                    raise ValueError("Feature vector contains non-finite values")
                
                if feature_vector.ndim == 1:
                    feature_vector = feature_vector.reshape(1, -1)
                elif feature_vector.ndim != 2 or feature_vector.shape[0] != 1:
                    raise ValueError(f"Invalid feature vector shape: {feature_vector.shape}")
                
                # Validate dimension matches index dimension
                dimension = feature_vector.shape[1]
                if self.vector_index and dimension != self.vector_index.dimension:
                    raise FeatureStoreError(
                        f"Feature dimension {dimension} does not match index dimension {self.vector_index.dimension}",
                        "DIMENSION_MISMATCH"
                    )
                
                # Store in backend
                feature_id = await self.storage_backend.store_feature(
                    feature_vector.flatten(), metadata
                )
                
                # Update cache
                self._metadata_cache[feature_id] = metadata
                if len(self._metadata_cache) > self._cache_size:
                    # Simple LRU: remove oldest entry
                    oldest_key = next(iter(self._metadata_cache))
                    del self._metadata_cache[oldest_key]
                
                # Update index if requested and available
                if (auto_update_index and self.vector_index):
                    try:
                        if not self._index_built:
                            await self.vector_index.build_index(feature_vector, [feature_id])
                            self._index_built = True
                        else:
                            await self.vector_index.add_vectors(
                                feature_vector, [feature_id]
                            )
                    except Exception as e:
                        self.logger.warning(f"Failed to update index: {str(e)}")
                        self.logger.warning(f"Failed to update index: {str(e)}")
                
                # Update statistics
                self._feature_count += 1
                self.operation_stats['features_stored'] += 1
                
                self.logger.debug(f"Stored feature: {feature_id}")
                return feature_id
                
            except Exception as e:
                self.error_stats['store_errors'] += 1
                self.logger.error(f"Failed to store feature: {str(e)}")
                
                if isinstance(e, QuantumFeatureStoreError):
                    raise
                
                raise QuantumFeatureStoreError(
                    f"Feature storage failed: {str(e)}",
                    "STORE_ERROR"
                )
    
    async def retrieve_feature(
        self,
        feature_id: str,
        include_vector: bool = True
    ) -> Tuple[Optional[FeatureVector], Optional[FeatureMetadata]]:
        """Retrieve feature vector and metadata."""
        if not self._initialized:
            await self.initialize()
        
        try:
            # Check cache for metadata
            metadata = self._metadata_cache.get(feature_id)
            
            # Retrieve from storage
            vector, stored_metadata = await self.storage_backend.retrieve_feature(
                feature_id, include_vector
            )
            
            # Use stored metadata if not cached
            if stored_metadata:
                metadata = stored_metadata
                self._metadata_cache[feature_id] = metadata
            
            # Update statistics
            self.operation_stats['features_retrieved'] += 1
            
            return vector, metadata
            
        except Exception as e:
            self.error_stats['retrieve_errors'] += 1
            self.logger.error(f"Failed to retrieve feature {feature_id}: {str(e)}")
            
            if isinstance(e, QuantumFeatureStoreError):
                raise
            
            raise QuantumFeatureStoreError(
                f"Feature retrieval failed: {str(e)}",
                "RETRIEVE_ERROR",
                {"feature_id": feature_id}
            )
    
    async def search_similar(self, query: SearchQuery) -> List[SearchResult]:
        """Search for similar features using vector index."""
        if not self._initialized:
            await self.initialize()
        
        if not self.vector_index or not self._index_built:
            raise VectorIndexError(
                "Vector index not available",
                "INDEX_NOT_AVAILABLE"
            )
        
        try:
            # Validate query
            query.validate()
            
            # Perform vector search
            result_ids, similarities, distances = await self.vector_index.search(
                query.query_vector,
                k=query.k
            )
            
            # Build results
            results = []
            
            for i, (feature_id, similarity, distance) in enumerate(
                zip(result_ids, similarities, distances)
            ):
                if not feature_id:  # Skip invalid results
                    continue
                
                # Apply filtering
                if query.min_similarity and similarity < query.min_similarity:
                    continue
                
                if query.max_distance and distance > query.max_distance:
                    continue
                
                # Get metadata if requested
                metadata = None
                feature_vector = None
                
                if query.include_metadata or query.feature_types or query.tags or query.source_files:
                    # Retrieve metadata for filtering
                    metadata = self._metadata_cache.get(feature_id)
                    if not metadata:
                        _, metadata = await self.retrieve_feature(feature_id, include_vector=False)
                    
                    # Apply metadata filters
                    if metadata:
                        if query.feature_types and metadata.feature_type not in query.feature_types:
                            continue
                        
                        if query.tags and not any(tag in metadata.tags for tag in query.tags):
                            continue
                        
                        if query.source_files and metadata.source_file not in query.source_files:
                            continue
                        
                        if query.date_range:
                            start_date, end_date = query.date_range
                            if not (start_date <= metadata.created_at <= end_date):
                                continue
                
                # Create result
                result = SearchResult(
                    feature_id=feature_id,
                    similarity_score=float(similarity),
                    distance=float(distance),
                    metadata=metadata if query.include_metadata else None,
                    feature_vector=feature_vector
                )
                
                results.append(result)
            
            # Update statistics
            self.operation_stats['searches_performed'] += 1
            
            self.logger.debug(f"Search completed: {len(results)} results")
            return results
            
        except Exception as e:
            self.error_stats['search_errors'] += 1
            self.logger.error(f"Search failed: {str(e)}")
            
            if isinstance(e, QuantumFeatureStoreError):
                raise
            
            raise VectorIndexError(
                f"Vector search failed: {str(e)}",
                "SEARCH_ERROR"
            )
    
    async def get_feature_store_stats(self) -> Dict[str, Any]:
        """Get comprehensive feature store statistics."""
        if not self._initialized:
            await self.initialize()
        
        try:
            # Get storage stats
            storage_stats = await self.storage_backend.get_storage_stats()
            
            # Combine with internal stats
            stats = {
                'feature_store': {
                    'total_features': self._feature_count,
                    'index_built': self._index_built,
                    'cached_metadata': len(self._metadata_cache)
                },
                'storage': storage_stats,
                'operations': dict(self.operation_stats),
                'errors': dict(self.error_stats),
                'vector_index': {
                    'available': self.vector_index is not None,
                    'built': self._index_built,
                    'type': self.vector_index.index_type.value if self.vector_index else None
                } if hasattr(self.vector_index, 'index_type') else {
                    'available': self.vector_index is not None,
                    'built': self._index_built
                }
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get stats: {str(e)}")
            raise QuantumFeatureStoreError(
                f"Stats retrieval failed: {str(e)}",
                "STATS_ERROR"
            )

    async def store_features_batch(
        self,
        batch_features: List[Tuple[FeatureVector, FeatureMetadata]],
        feature_type: FeatureType = FeatureType.EMBEDDING
    ) -> List[str]:
        """Store multiple features in a batch."""
        feature_ids = []
        for vector, metadata in batch_features:
            fid = await self.store_feature(vector, metadata, feature_type, auto_update_index=True)
            feature_ids.append(fid)
        return feature_ids
        
    async def get_statistics(self) -> Dict[str, Any]:
        """Get storage and index statistics (alias for compatibility)."""
        stats = await self.storage_backend.get_storage_stats()
        stats_copy = dict(stats)
        if 'features_by_type' in stats_copy:
            stats_copy['feature_types'] = stats_copy['features_by_type']
        db_path = Path(stats_copy.get('database_path', ''))
        stats_copy['storage_size_bytes'] = db_path.stat().st_size if db_path.exists() else 0
        return stats_copy



# Example usage and testing
async def main():
    """Example usage of the quantum feature store."""
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create temporary database
    db_path = Path("quantum_features.db")
    
    try:
        # Initialize storage backend
        storage = SQLiteFeatureStorage(db_path)
        
        # Initialize vector index
        vector_index = FAISSVectorIndex(
            dimension=128,
            index_type=IndexingMethod.FAISS_FLAT,
            metric=SimilarityMetric.COSINE
        )
        
        # Create feature store
        feature_store = QuantumFeatureStore(
            storage_backend=storage,
            vector_index=vector_index,
            default_dimension=128
        )
        
        await feature_store.initialize()
        
        # Generate and store test features
        print("Storing test features...")
        feature_ids = []
        
        for i in range(10):
            # Generate random feature vector
            feature_vector = np.random.randn(128).astype(np.float64)
            feature_vector = feature_vector / np.linalg.norm(feature_vector)  # Normalize
            
            # Create metadata
            metadata = FeatureMetadata(
                feature_type=FeatureType.EMBEDDING,
                source_file=f"test_audio_{i}.wav",
                tags=[f"test", f"group_{i%3}"],
                quality_score=np.random.uniform(0.7, 1.0)
            )
            
            # Store feature
            feature_id = await feature_store.store_feature(feature_vector, metadata)
            feature_ids.append(feature_id)
            
            print(f"Stored feature {i+1}: {feature_id}")
        
        # Perform similarity search
        print("\nPerforming similarity search...")
        
        # Use first stored feature as query
        query_vector, _ = await feature_store.retrieve_feature(feature_ids[0])
        
        search_query = SearchQuery(
            query_vector=query_vector,
            k=5,
            similarity_metric=SimilarityMetric.COSINE,
            include_metadata=True
        )
        
        results = await feature_store.search_similar(search_query)
        
        print(f"Search results: {len(results)} matches")
        for i, result in enumerate(results):
            print(f"  {i+1}. ID: {result.feature_id}")
            print(f"      Similarity: {result.similarity_score:.4f}")
            print(f"      Distance: {result.distance:.4f}")
            if result.metadata:
                print(f"      Source: {result.metadata.source_file}")
                print(f"      Tags: {result.metadata.tags}")
        
        # Get statistics
        print("\nFeature store statistics:")
        stats = await feature_store.get_feature_store_stats()
        
        print(f"Total features: {stats['feature_store']['total_features']}")
        print(f"Index built: {stats['feature_store']['index_built']}")
        print(f"Storage size: {stats['storage']['storage_size_mb']:.2f} MB")
        print(f"Operations performed: {stats['operations']}")
        
        if stats['errors']:
            print(f"Errors: {stats['errors']}")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        if db_path.exists():
            db_path.unlink()


if __name__ == "__main__":
    asyncio.run(main())
