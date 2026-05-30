"""
Unit tests for the Quantum Feature Store
=======================================

Tests for the feature store and vector indexing components.
"""

import pytest
import asyncio
import numpy as np
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from typing import List

# Import the components to test
from quantum_feature_store import (
    QuantumFeatureStore,
    FeatureMetadata,
    SearchQuery,
    SearchResult,
    FeatureType,
    SQLiteFeatureStorage,
    FAISSVectorIndex,
    FeatureStorageProtocol,
    VectorIndexProtocol,
    FeatureVector,
    FeatureStoreError,
    VectorIndexError,
)


class TestFeatureMetadata:
    """Test FeatureMetadata class."""

    def test_feature_metadata_creation(self):
        """Test FeatureMetadata creation."""
        metadata = FeatureMetadata(
            source_file="test_audio.wav",
            duration=30.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING,
            additional_info={"artist": "Test Artist", "genre": "Test Genre"}
        )
        
        assert metadata.source_file == "test_audio.wav"
        assert metadata.duration == 30.0
        assert metadata.sample_rate == 22050
        assert metadata.feature_type == FeatureType.EMBEDDING
        assert metadata.additional_info["artist"] == "Test Artist"
        assert metadata.additional_info["genre"] == "Test Genre"

    def test_feature_metadata_validation(self):
        """Test FeatureMetadata validation."""
        # Valid metadata
        metadata = FeatureMetadata(
            source_file="test.wav",
            duration=10.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING
        )
        assert metadata is not None
        
        # Test invalid duration
        with pytest.raises(ValueError):
            FeatureMetadata(
                source_file="test.wav",
                duration=-1.0,
                sample_rate=22050,
                feature_type=FeatureType.EMBEDDING
            )
        
        # Test invalid sample rate
        with pytest.raises(ValueError):
            FeatureMetadata(
                source_file="test.wav",
                duration=10.0,
                sample_rate=0,
                feature_type=FeatureType.EMBEDDING
            )


class TestSearchQuery:
    """Test SearchQuery class."""

    def test_search_query_creation(self):
        """Test SearchQuery creation."""
        query_vector = np.random.rand(128).astype(np.float32)
        query = SearchQuery(
            vector=query_vector,
            top_k=10,
            similarity_threshold=0.8,
            feature_type=FeatureType.EMBEDDING,
            filters={"duration_min": 10.0, "duration_max": 60.0}
        )
        
        assert np.array_equal(query.vector, query_vector)
        assert query.top_k == 10
        assert query.similarity_threshold == 0.8
        assert query.feature_type == FeatureType.EMBEDDING
        assert query.filters["duration_min"] == 10.0
        assert query.filters["duration_max"] == 60.0

    def test_search_query_validation(self):
        """Test SearchQuery validation."""
        query_vector = np.random.rand(128).astype(np.float32)
        
        # Valid query
        query = SearchQuery(
            vector=query_vector,
            top_k=5,
            similarity_threshold=0.5
        )
        assert query is not None
        
        # Test invalid top_k
        with pytest.raises(ValueError):
            SearchQuery(
                vector=query_vector,
                top_k=0,
                similarity_threshold=0.5
            )
        
        # Test invalid similarity threshold
        with pytest.raises(ValueError):
            SearchQuery(
                vector=query_vector,
                top_k=5,
                similarity_threshold=1.5
            )


class TestSearchResult:
    """Test SearchResult class."""

    def test_search_result_creation(self):
        """Test SearchResult creation."""
        feature_vector = np.random.rand(128).astype(np.float32)
        metadata = FeatureMetadata(
            source_file="test.wav",
            duration=30.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING
        )
        
        result = SearchResult(
            feature_id="test_id_123",
            vector=feature_vector,
            metadata=metadata,
            similarity_score=0.95,
            rank=1
        )
        
        assert result.feature_id == "test_id_123"
        assert np.array_equal(result.vector, feature_vector)
        assert result.metadata == metadata
        assert result.similarity_score == 0.95
        assert result.rank == 1


class TestSQLiteFeatureStorage:
    """Test SQLiteFeatureStorage implementation."""

    @pytest.fixture
    def temp_db_path(self):
        """Create temporary database path."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as temp_file:
            db_path = temp_file.name
        yield db_path
        import gc
        import time
        gc.collect()
        for _ in range(5):
            try:
                if os.path.exists(db_path):
                    os.unlink(db_path)
                break
            except (PermissionError, OSError):
                time.sleep(0.1)

    @pytest.mark.asyncio
    async def test_storage_initialization(self, temp_db_path):
        """Test storage initialization."""
        storage = SQLiteFeatureStorage(temp_db_path)
        await storage.initialize()
        
        # Verify database was created
        assert os.path.exists(temp_db_path)
        
        # Test connection
        assert storage.connection is not None

    @pytest.mark.asyncio
    async def test_store_and_retrieve_feature(self, temp_db_path):
        """Test storing and retrieving features."""
        storage = SQLiteFeatureStorage(temp_db_path)
        await storage.initialize()
        
        # Create test data
        feature_vector = np.random.rand(128).astype(np.float32)
        metadata = FeatureMetadata(
            source_file="test_audio.wav",
            duration=30.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING
        )
        
        # Store feature
        feature_id = await storage.store_feature(
            feature_vector,
            metadata,
            FeatureType.EMBEDDING
        )
        
        assert feature_id is not None
        
        # Retrieve feature
        retrieved_vector, retrieved_metadata = await storage.get_feature(feature_id)
        
        assert np.array_equal(retrieved_vector, feature_vector)
        assert retrieved_metadata.source_file == metadata.source_file
        assert retrieved_metadata.duration == metadata.duration
        assert retrieved_metadata.sample_rate == metadata.sample_rate
        assert retrieved_metadata.feature_type == metadata.feature_type

    @pytest.mark.asyncio
    async def test_list_features(self, temp_db_path):
        """Test listing features."""
        storage = SQLiteFeatureStorage(temp_db_path)
        await storage.initialize()
        
        # Store multiple features
        for i in range(5):
            feature_vector = np.random.rand(128).astype(np.float32)
            metadata = FeatureMetadata(
                source_file=f"audio_{i}.wav",
                duration=30.0,
                sample_rate=22050,
                feature_type=FeatureType.EMBEDDING
            )
            await storage.store_feature(feature_vector, metadata, FeatureType.EMBEDDING)
        
        # List features
        features = await storage.list_features(limit=10)
        
        assert len(features) == 5
        for feature_id, metadata in features:
            assert feature_id is not None
            assert metadata.source_file.startswith("audio_")

    @pytest.mark.asyncio
    async def test_delete_feature(self, temp_db_path):
        """Test deleting features."""
        storage = SQLiteFeatureStorage(temp_db_path)
        await storage.initialize()
        
        # Store feature
        feature_vector = np.random.rand(128).astype(np.float32)
        metadata = FeatureMetadata(
            source_file="test.wav",
            duration=30.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING
        )
        
        feature_id = await storage.store_feature(
            feature_vector,
            metadata,
            FeatureType.EMBEDDING
        )
        
        # Verify feature exists
        retrieved_vector, retrieved_metadata = await storage.get_feature(feature_id)
        assert retrieved_vector is not None
        
        # Delete feature
        await storage.delete_feature(feature_id)
        
        # Verify feature is deleted
        with pytest.raises(FeatureStoreError):
            await storage.get_feature(feature_id)

    @pytest.mark.asyncio
    async def test_storage_error_handling(self, temp_db_path):
        """Test storage error handling."""
        storage = SQLiteFeatureStorage(temp_db_path)
        await storage.initialize()
        
        # Test retrieving non-existent feature
        with pytest.raises(FeatureStoreError):
            await storage.get_feature("non_existent_id")
        
        # Test deleting non-existent feature
        with pytest.raises(FeatureStoreError):
            await storage.delete_feature("non_existent_id")

    @pytest.mark.asyncio
    async def test_storage_validations_and_failures(self, temp_db_path):
        """Test validation error cases and auto-initialization in SQLiteFeatureStorage."""
        # Test auto-initialization
        storage_uninit = SQLiteFeatureStorage(temp_db_path)
        feature_vector = np.random.rand(128).astype(np.float32)
        metadata = FeatureMetadata(
            source_file="test.wav",
            duration=30.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING
        )
        await storage_uninit.store_feature(feature_vector, metadata, FeatureType.EMBEDDING)
        assert storage_uninit._initialized is True

        # Test storing non-numpy array
        storage = SQLiteFeatureStorage(temp_db_path)
        await storage.initialize()
        with pytest.raises(FeatureStoreError, match="Feature vector must be numpy array"):
            await storage.store_feature([1.0, 2.0], metadata, FeatureType.EMBEDDING)

        # Test storing non-finite vector values
        with pytest.raises(FeatureStoreError, match="contains non-finite values"):
            await storage.store_feature(np.array([1.0, np.nan]), metadata, FeatureType.EMBEDDING)

        # Test retrieve_feature exception block
        with patch("aiosqlite.connect", side_effect=RuntimeError("DB locked")):
            with pytest.raises(FeatureStoreError, match="Feature retrieval failed"):
                await storage.retrieve_feature("some_id")
                
        # Test delete_feature exception block
        with patch("aiosqlite.connect", side_effect=RuntimeError("DB locked")):
            with pytest.raises(FeatureStoreError, match="Feature deletion failed"):
                await storage.delete_feature("some_id")

        # Test initialization failure with invalid db path
        storage_fail = SQLiteFeatureStorage("/invalid_dir/non_existent_subdir/fail.db")
        with pytest.raises(FeatureStoreError, match="Failed to initialize SQLite storage"):
            await storage_fail.initialize()



class TestFAISSVectorIndex:
    """Test FAISSVectorIndex implementation."""

    @pytest.fixture
    def temp_index_path(self):
        """Create temporary index path."""
        with tempfile.NamedTemporaryFile(suffix=".index", delete=False) as temp_file:
            index_path = temp_file.name
        yield index_path
        import gc
        import time
        gc.collect()
        for _ in range(5):
            try:
                if os.path.exists(index_path):
                    os.unlink(index_path)
                break
            except (PermissionError, OSError):
                time.sleep(0.1)

    @pytest.mark.asyncio
    async def test_index_initialization(self, temp_index_path):
        """Test index initialization."""
        index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        await index.initialize()
        
        assert index.dimension == 128
        assert index.index is not None

    @pytest.mark.asyncio
    async def test_add_and_search_vectors(self, temp_index_path):
        """Test adding and searching vectors."""
        index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        await index.initialize()
        
        # Add vectors
        vectors = []
        for i in range(10):
            vector = np.random.rand(128).astype(np.float32)
            vectors.append(vector)
            await index.add_vector(f"id_{i}", vector)
        
        # Search for similar vectors
        query_vector = np.random.rand(128).astype(np.float32)
        results = await index.search_similar(query_vector, top_k=5)
        
        assert len(results) == 5
        for result in results:
            assert result.feature_id is not None
            assert result.similarity_score >= 0.0
            assert result.similarity_score <= 1.0

    @pytest.mark.asyncio
    async def test_index_persistence(self, temp_index_path):
        """Test index persistence."""
        # Create and populate index
        index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        await index.initialize()
        
        # Add vectors
        for i in range(5):
            vector = np.random.rand(128).astype(np.float32)
            await index.add_vector(f"id_{i}", vector)
        
        # Save index
        await index.save()
        
        # Create new index instance and load
        new_index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        await new_index.initialize()
        await new_index.load()
        
        # Verify vectors are still there
        query_vector = np.random.rand(128).astype(np.float32)
        results = await new_index.search_similar(query_vector, top_k=5)
        
        assert len(results) == 5

    @pytest.mark.asyncio
    async def test_index_error_handling(self, temp_index_path):
        """Test index error handling."""
        index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        await index.initialize()
        
        # Test invalid vector dimension
        invalid_vector = np.random.rand(64).astype(np.float32)  # Wrong dimension
        with pytest.raises(VectorIndexError):
            await index.add_vector("test_id", invalid_vector)
        
        # Test invalid top_k
        query_vector = np.random.rand(128).astype(np.float32)
        with pytest.raises(ValueError):
            await index.search_similar(query_vector, top_k=0)


class TestQuantumFeatureStore:
    """Test QuantumFeatureStore integration."""

    @pytest.fixture
    def temp_db_path(self):
        """Create temporary database path."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as temp_file:
            db_path = temp_file.name
        yield db_path
        import gc
        import time
        gc.collect()
        for _ in range(5):
            try:
                if os.path.exists(db_path):
                    os.unlink(db_path)
                break
            except (PermissionError, OSError):
                time.sleep(0.1)

    @pytest.fixture
    def temp_index_path(self):
        """Create temporary index path."""
        with tempfile.NamedTemporaryFile(suffix=".index", delete=False) as temp_file:
            index_path = temp_file.name
        yield index_path
        import gc
        import time
        gc.collect()
        for _ in range(5):
            try:
                if os.path.exists(index_path):
                    os.unlink(index_path)
                break
            except (PermissionError, OSError):
                time.sleep(0.1)

    @pytest.mark.asyncio
    async def test_feature_store_initialization(self, temp_db_path, temp_index_path):
        """Test feature store initialization."""
        storage = SQLiteFeatureStorage(temp_db_path)
        vector_index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        feature_store = QuantumFeatureStore(storage, vector_index)
        
        await feature_store.initialize()
        
        assert feature_store.storage is not None
        assert feature_store.vector_index is not None

    @pytest.mark.asyncio
    async def test_store_and_search_features(self, temp_db_path, temp_index_path):
        """Test storing and searching features."""
        storage = SQLiteFeatureStorage(temp_db_path)
        vector_index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        feature_store = QuantumFeatureStore(storage, vector_index)
        await feature_store.initialize()
        
        # Store features
        for i in range(10):
            feature_vector = np.random.rand(128).astype(np.float32)
            metadata = FeatureMetadata(
                source_file=f"audio_{i}.wav",
                duration=30.0,
                sample_rate=22050,
                feature_type=FeatureType.EMBEDDING
            )
            
            feature_id = await feature_store.store_feature(
                feature_vector,
                metadata=metadata,
                feature_type=FeatureType.EMBEDDING
            )
            
            assert feature_id is not None
        
        # Search for similar features
        query_vector = np.random.rand(128).astype(np.float32)
        query = SearchQuery(
            vector=query_vector,
            top_k=5,
            similarity_threshold=0.5
        )
        
        results = await feature_store.search_similar(query)
        
        assert len(results) > 0
        for result in results:
            assert isinstance(result, SearchResult)
            assert result.feature_id is not None
            assert result.similarity_score >= 0.0
            assert result.similarity_score <= 1.0

    @pytest.mark.asyncio
    async def test_feature_store_auto_indexing(self, temp_db_path, temp_index_path):
        """Test automatic index updating."""
        storage = SQLiteFeatureStorage(temp_db_path)
        vector_index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        feature_store = QuantumFeatureStore(storage, vector_index)
        await feature_store.initialize()
        
        # Store features with auto-indexing enabled
        for i in range(5):
            feature_vector = np.random.rand(128).astype(np.float32)
            metadata = FeatureMetadata(
                source_file=f"audio_{i}.wav",
                duration=30.0,
                sample_rate=22050,
                feature_type=FeatureType.EMBEDDING
            )
            
            await feature_store.store_feature(
                feature_vector,
                metadata=metadata,
                feature_type=FeatureType.EMBEDDING,
                auto_update_index=True
            )
        
        # Verify index was updated
        query_vector = np.random.rand(128).astype(np.float32)
        query = SearchQuery(
            vector=query_vector,
            top_k=5,
            similarity_threshold=0.5
        )
        
        results = await feature_store.search_similar(query)
        assert len(results) > 0

    @pytest.mark.asyncio
    async def test_feature_store_batch_operations(self, temp_db_path, temp_index_path):
        """Test batch operations."""
        storage = SQLiteFeatureStorage(temp_db_path)
        vector_index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        feature_store = QuantumFeatureStore(storage, vector_index)
        await feature_store.initialize()
        
        # Prepare batch data
        batch_features = []
        for i in range(10):
            feature_vector = np.random.rand(128).astype(np.float32)
            metadata = FeatureMetadata(
                source_file=f"audio_{i}.wav",
                duration=30.0,
                sample_rate=22050,
                feature_type=FeatureType.EMBEDDING
            )
            batch_features.append((feature_vector, metadata))
        
        # Store batch
        feature_ids = await feature_store.store_features_batch(
            batch_features,
            feature_type=FeatureType.EMBEDDING
        )
        
        assert len(feature_ids) == 10
        for feature_id in feature_ids:
            assert feature_id is not None

    @pytest.mark.asyncio
    async def test_feature_store_statistics(self, temp_db_path, temp_index_path):
        """Test feature store statistics."""
        storage = SQLiteFeatureStorage(temp_db_path)
        vector_index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        feature_store = QuantumFeatureStore(storage, vector_index)
        await feature_store.initialize()
        
        # Store some features
        for i in range(5):
            feature_vector = np.random.rand(128).astype(np.float32)
            metadata = FeatureMetadata(
                source_file=f"audio_{i}.wav",
                duration=30.0,
                sample_rate=22050,
                feature_type=FeatureType.EMBEDDING
            )
            await feature_store.store_feature(
                feature_vector,
                metadata=metadata,
                feature_type=FeatureType.EMBEDDING
            )
        
        # Get statistics
        stats = await feature_store.get_statistics()
        
        assert "total_features" in stats
        assert "feature_types" in stats
        assert "storage_size_bytes" in stats
        assert stats["total_features"] == 5

    @pytest.mark.asyncio
    async def test_feature_store_error_handling(self, temp_db_path, temp_index_path):
        """Test feature store error handling."""
        storage = SQLiteFeatureStorage(temp_db_path)
        vector_index = FAISSVectorIndex(dimension=128, index_path=temp_index_path)
        feature_store = QuantumFeatureStore(storage, vector_index)
        await feature_store.initialize()
        
        # Test invalid feature vector
        invalid_vector = np.random.rand(64).astype(np.float32)  # Wrong dimension
        metadata = FeatureMetadata(
            source_file="test.wav",
            duration=30.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING
        )
        
        with pytest.raises(FeatureStoreError):
            await feature_store.store_feature(
                invalid_vector,
                metadata=metadata,
                feature_type=FeatureType.EMBEDDING
            )


class TestProtocols:
    """Test protocol implementations."""

    def test_feature_storage_protocol(self):
        """Test FeatureStorageProtocol."""
        # Create mock implementation
        class MockFeatureStorage:
            async def initialize(self):
                pass
            
            async def store_feature(self, vector, metadata, feature_type):
                return "mock_id"
            
            async def get_feature(self, feature_id):
                return np.random.rand(128), FeatureMetadata(
                    source_file="test.wav",
                    duration=30.0,
                    sample_rate=22050,
                    feature_type=FeatureType.EMBEDDING
                )
        
        # Verify it implements the protocol
        storage = MockFeatureStorage()
        assert hasattr(storage, 'initialize')
        assert hasattr(storage, 'store_feature')
        assert hasattr(storage, 'get_feature')
        assert callable(storage.initialize)
        assert callable(storage.store_feature)
        assert callable(storage.get_feature)

    def test_vector_index_protocol(self):
        """Test VectorIndexProtocol."""
        # Create mock implementation
        class MockVectorIndex:
            async def initialize(self):
                pass
            
            async def add_vector(self, feature_id, vector):
                pass
            
            async def search_similar(self, query_vector, top_k):
                return []
        
        # Verify it implements the protocol
        index = MockVectorIndex()
        assert hasattr(index, 'initialize')
        assert hasattr(index, 'add_vector')
        assert hasattr(index, 'search_similar')
        assert callable(index.initialize)
        assert callable(index.add_vector)
        assert callable(index.search_similar)

class TestFeatureStoreCompatibility:
    """Test compatibility mapping fields and validation logic in models."""

    def test_feature_metadata_compatibility_fields(self):
        """Test compatibility mappings and validation in FeatureMetadata."""
        # Test audio_duration maps to duration
        metadata = FeatureMetadata(
            source_file="test.wav",
            audio_duration=15.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING
        )
        assert metadata.duration == 15.0
        assert metadata.audio_duration == 15.0

        # Test additional_info maps to custom_attributes
        info = {"genre": "ambient"}
        metadata2 = FeatureMetadata(
            source_file="test.wav",
            duration=10.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING,
            custom_attributes=info
        )
        assert metadata2.additional_info == info
        assert metadata2.custom_attributes == info

        # Test invalid audio_duration
        with pytest.raises(ValueError):
            FeatureMetadata(
                source_file="test.wav",
                audio_duration=-5.0,
                sample_rate=22050,
                feature_type=FeatureType.EMBEDDING
            )

    def test_search_query_mappings_and_validation(self):
        """Test compatibility properties, validate() and errors in SearchQuery."""
        query_vector = np.random.rand(128).astype(np.float32)
        
        # Test query_vector maps to vector, k maps to top_k, min_similarity maps to similarity_threshold
        query = SearchQuery(
            query_vector=query_vector,
            k=5,
            min_similarity=0.75
        )
        assert np.array_equal(query.vector, query_vector)
        assert query.top_k == 5
        assert query.similarity_threshold == 0.75

        # Test validation error on top_k
        with pytest.raises(ValueError):
            SearchQuery(
                query_vector=query_vector,
                top_k=-1
            )
        
        # Test validation error on min_similarity
        with pytest.raises(ValueError):
            SearchQuery(
                query_vector=query_vector,
                min_similarity=1.5
            )

        # Test SearchQuery.validate() success
        query.validate()

        # Test SearchQuery.validate() error when vector is not numpy array
        query_invalid_vec = SearchQuery(query_vector=None)
        with pytest.raises(ValueError):
            query_invalid_vec.validate()

        # Test SearchQuery.validate() error when vector contains non-finite values
        non_finite_vec = np.array([1.0, np.nan, 3.0])
        query_non_finite = SearchQuery(query_vector=non_finite_vec)
        with pytest.raises(ValueError):
            query_non_finite.validate()

        # Test SearchQuery.validate() error on invalid k
        query_invalid_k = SearchQuery(query_vector=query_vector)
        query_invalid_k.k = -2
        with pytest.raises(ValueError):
            query_invalid_k.validate()

        # Test SearchQuery.validate() error on invalid min_similarity
        query_invalid_sim = SearchQuery(query_vector=query_vector)
        query_invalid_sim.min_similarity = -0.5
        with pytest.raises(ValueError):
            query_invalid_sim.validate()

        # Test SearchQuery.validate() error on invalid max_distance
        query_invalid_dist = SearchQuery(query_vector=query_vector)
        query_invalid_dist.max_distance = -1.0
        with pytest.raises(ValueError):
            query_invalid_dist.validate()

    def test_search_result_mappings_and_to_dict(self):
        """Test mappings and serialization in SearchResult."""
        vector = np.random.rand(128).astype(np.float32)
        metadata = FeatureMetadata(
            source_file="test.wav",
            duration=30.0,
            sample_rate=22050,
            feature_type=FeatureType.EMBEDDING
        )
        result = SearchResult(
            feature_id="feat_123",
            similarity_score=0.92,
            distance=0.08,
            feature_vector=vector,
            metadata=metadata
        )
        assert np.array_equal(result.vector, vector)
        
        # Serialize to dict and check fields
        res_dict = result.to_dict()
        assert res_dict["feature_id"] == "feat_123"
        assert res_dict["similarity_score"] == 0.92
        assert res_dict["distance"] == 0.08
        assert "metadata" in res_dict
        assert res_dict["metadata"]["source_file"] == "test.wav"
        assert "feature_vector" in res_dict
        assert len(res_dict["feature_vector"]) == 128

    @pytest.mark.asyncio
    async def test_feature_store_cache_eviction_and_errors(self):
        """Test metadata cache LRU eviction and storage backend error handling in QuantumFeatureStore."""
        # Create mock implementations
        storage = Mock()
        if hasattr(storage, 'initialize'):
            delattr(storage, 'initialize')
        storage.get_storage_stats = AsyncMock(return_value={"total_features": 0})
        storage.store_feature = AsyncMock(side_effect=["feat_1", "feat_2", "feat_3"])
        
        feature_store = QuantumFeatureStore(storage)
        await feature_store.initialize()
        
        # Set cache size to 2 to trigger LRU eviction
        feature_store._cache_size = 2
        
        vec = np.random.rand(128).astype(np.float32)
        await feature_store.store_feature(vec, FeatureMetadata(source_file="f1.wav"))
        await feature_store.store_feature(vec, FeatureMetadata(source_file="f2.wav"))
        await feature_store.store_feature(vec, FeatureMetadata(source_file="f3.wav"))
        
        # Eviction should have happened: "feat_1" should be evicted
        assert "feat_1" not in feature_store._metadata_cache
        assert "feat_2" in feature_store._metadata_cache
        assert "feat_3" in feature_store._metadata_cache

        # Now retrieve "feat_1" which is not in the cache, but is in the storage
        storage.retrieve_feature = AsyncMock(return_value=(vec, FeatureMetadata(source_file="f1.wav")))
        vec_retrieved, meta_retrieved = await feature_store.retrieve_feature("feat_1")
        assert np.array_equal(vec_retrieved, vec)
        assert meta_retrieved.source_file == "f1.wav"
        
        # Check that it got re-added to the cache
        assert "feat_1" in feature_store._metadata_cache

        # Test store error handling
        storage.store_feature = AsyncMock(side_effect=RuntimeError("Storage full"))
        with pytest.raises(Exception):
            await feature_store.store_feature(vec, FeatureMetadata(source_file="error.wav"))

        # Test retrieve error handling
        storage.retrieve_feature = AsyncMock(side_effect=RuntimeError("Retrieve failed"))
        with pytest.raises(Exception):
            await feature_store.retrieve_feature("feat_1")

    @pytest.mark.asyncio
    async def test_feature_store_search_filters(self):
        """Test metadata filtering logic in QuantumFeatureStore.search_similar."""
        storage = Mock()
        if hasattr(storage, 'initialize'):
            delattr(storage, 'initialize')
        storage.get_storage_stats = AsyncMock(return_value={"total_features": 0})
        
        index = Mock()
        if hasattr(index, 'initialize'):
            delattr(index, 'initialize')
        # Return three lists: result_ids, similarities, distances
        index.search = AsyncMock(return_value=(
            ["feat_1", "feat_2"],
            [0.9, 0.4],
            [0.1, 0.6]
        ))
        
        feature_store = QuantumFeatureStore(storage, vector_index=index)
        await feature_store.initialize()
        feature_store._index_built = True
        
        from datetime import datetime, timedelta
        now = datetime.now()
        
        # Populate cache with metadata
        meta_1 = FeatureMetadata(
            source_file="f1.wav",
            feature_type=FeatureType.EMBEDDING,
            tags=["guitar", "instrumental"],
            created_at=now - timedelta(days=2)
        )
        meta_2 = FeatureMetadata(
            source_file="f2.wav",
            feature_type=FeatureType.TEMPORAL,
            tags=["vocal"],
            created_at=now
        )
        feature_store._metadata_cache["feat_1"] = meta_1
        feature_store._metadata_cache["feat_2"] = meta_2
        
        # Test max_distance filter
        query_dist = SearchQuery(
            query_vector=np.random.rand(128).astype(np.float32),
            max_distance=0.3
        )
        results = await feature_store.search_similar(query_dist)
        # Only feat_1 has distance 0.1 <= 0.3
        assert len(results) == 1
        assert results[0].feature_id == "feat_1"
        
        # Test feature_types filter
        query_type = SearchQuery(
            query_vector=np.random.rand(128).astype(np.float32),
            feature_types=[FeatureType.TEMPORAL]
        )
        results_type = await feature_store.search_similar(query_type)
        assert len(results_type) == 1
        assert results_type[0].feature_id == "feat_2"
        
        # Test tags filter
        query_tags = SearchQuery(
            query_vector=np.random.rand(128).astype(np.float32),
            tags=["guitar"]
        )
        results_tags = await feature_store.search_similar(query_tags)
        assert len(results_tags) == 1
        assert results_tags[0].feature_id == "feat_1"
        
        # Test source_files filter
        query_files = SearchQuery(
            query_vector=np.random.rand(128).astype(np.float32),
            source_files=["f2.wav"]
        )
        results_files = await feature_store.search_similar(query_files)
        assert len(results_files) == 1
        assert results_files[0].feature_id == "feat_2"
        
        # Test date_range filter
        query_dates = SearchQuery(
            query_vector=np.random.rand(128).astype(np.float32),
            date_range=(now - timedelta(days=3), now - timedelta(days=1))
        )
        results_dates = await feature_store.search_similar(query_dates)
        assert len(results_dates) == 1
        assert results_dates[0].feature_id == "feat_1"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
 