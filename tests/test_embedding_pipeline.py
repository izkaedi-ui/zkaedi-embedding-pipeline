"""
Unit tests for the Quantum Embedding Pipeline
============================================

Tests for quantum-precision embedding extraction with comprehensive error handling.
"""

import asyncio
import pickle
import tempfile
from pathlib import Path
from typing import Any, Dict
from unittest.mock import AsyncMock, Mock, patch

import numpy as np
import pytest

# Import the components to test
from embedding_pipeline import (EPSILON_TOLERANCE, MAX_EMBEDDING_DIMENSION,
                                MIN_EMBEDDING_DIMENSION,
                                NORMALIZATION_TOLERANCE, AudioProcessingError,
                                EmbeddingCache, EmbeddingExtractionError,
                                NormalizationError, ProcessingMetrics,
                                QuantumEmbeddingExtractor, QuantumNormalizer,
                                ValidationError)


class TestQuantumNormalizer:
    """Test quantum precision normalizer."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.normalizer = QuantumNormalizer(
            norm_type='l2',
            tolerance=NORMALIZATION_TOLERANCE,
            epsilon=EPSILON_TOLERANCE
        )
    
    def test_normalizer_initialization(self):
        """Test normalizer initialization with valid parameters."""
        normalizer = QuantumNormalizer()
        assert normalizer.norm_type == 'l2'
        assert normalizer.tolerance == NORMALIZATION_TOLERANCE
        assert normalizer.epsilon == EPSILON_TOLERANCE
    
    def test_normalizer_invalid_initialization(self):
        """Test normalizer initialization with invalid parameters."""
        with pytest.raises(AssertionError):
            QuantumNormalizer(tolerance=-1.0)
        
        with pytest.raises(AssertionError):
            QuantumNormalizer(epsilon=-1.0)
        
        with pytest.raises(AssertionError):
            QuantumNormalizer(norm_type='invalid')
    
    def test_normalize_valid_vector(self):
        """Test normalization of valid vector."""
        vector = np.array([1.0, 2.0, 3.0], dtype=np.float64)
        normalized, error = self.normalizer.normalize(vector)
        
        # Check normalization
        expected_norm = np.linalg.norm(vector)
        expected_normalized = vector / expected_norm
        
        np.testing.assert_array_almost_equal(normalized, expected_normalized)
        assert error < NORMALIZATION_TOLERANCE
        assert np.linalg.norm(normalized) == pytest.approx(1.0, abs=1e-10)
    
    def test_normalize_zero_vector(self):
        """Test normalization of zero vector."""
        vector = np.zeros(3, dtype=np.float64)
        normalized, error = self.normalizer.normalize(vector)
        
        # Should use epsilon normalization
        expected = vector / EPSILON_TOLERANCE
        np.testing.assert_array_almost_equal(normalized, expected)
        assert error == EPSILON_TOLERANCE
    
    def test_normalize_invalid_input(self):
        """Test normalization with invalid input."""
        # Non-numpy array
        with pytest.raises(ValidationError):
            self.normalizer.normalize([1, 2, 3])
        
        # 2D array
        with pytest.raises(ValidationError):
            self.normalizer.normalize(np.array([[1, 2], [3, 4]]))
        
        # Empty vector
        with pytest.raises(ValidationError):
            self.normalizer.normalize(np.array([]))
        
        # Vector with non-finite values
        with pytest.raises(ValidationError):
            self.normalizer.normalize(np.array([1.0, np.nan, 3.0]))
        
        # Vector too large
        large_vector = np.random.randn(MAX_EMBEDDING_DIMENSION + 1)
        with pytest.raises(ValidationError):
            self.normalizer.normalize(large_vector)
    
    def test_normalize_different_norms(self):
        """Test normalization with different norm types."""
        vector = np.array([1.0, 2.0, 3.0], dtype=np.float64)
        
        # L1 norm
        l1_normalizer = QuantumNormalizer(norm_type='l1')
        normalized_l1, _ = l1_normalizer.normalize(vector)
        assert np.linalg.norm(normalized_l1, ord=1) == pytest.approx(1.0, abs=1e-10)
        
        # Max norm
        max_normalizer = QuantumNormalizer(norm_type='max')
        normalized_max, _ = max_normalizer.normalize(vector)
        assert np.linalg.norm(normalized_max, ord=np.inf) == pytest.approx(1.0, abs=1e-10)
    
    def test_normalize_precision_validation(self):
        """Test quantum precision validation."""
        # Create vector that would cause precision issues
        vector = np.array([1e-15, 1e-15, 1e-15], dtype=np.float64)
        normalized, error = self.normalizer.normalize(vector)
        
        # Should still be finite
        assert np.all(np.isfinite(normalized))
        assert np.linalg.norm(normalized) == pytest.approx(1.0, abs=1e-10)


class TestEmbeddingCache:
    """Test thread-safe LRU cache for embeddings."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.cache = EmbeddingCache(max_size=3, ttl_seconds=1)
    
    @pytest.mark.asyncio
    async def test_cache_initialization(self):
        """Test cache initialization."""
        assert self.cache.max_size == 3
        assert self.cache.ttl_seconds == 1
        assert len(self.cache.cache) == 0
    
    @pytest.mark.asyncio
    async def test_cache_set_and_get(self):
        """Test basic cache set and get operations."""
        audio_features = np.random.randn(128).astype(np.float64)
        embedding = np.random.randn(512).astype(np.float64)
        norm_error = 0.001
        
        # Set cache
        await self.cache.set(audio_features, embedding, norm_error)
        
        # Get from cache
        result = await self.cache.get(audio_features)
        assert result is not None
        
        cached_embedding, cached_error = result
        np.testing.assert_array_equal(cached_embedding, embedding)
        assert cached_error == norm_error
    
    @pytest.mark.asyncio
    async def test_cache_miss(self):
        """Test cache miss behavior."""
        audio_features = np.random.randn(128).astype(np.float64)
        
        # Try to get non-existent entry
        result = await self.cache.get(audio_features)
        assert result is None
    
    @pytest.mark.asyncio
    async def test_cache_ttl_expiration(self):
        """Test TTL expiration."""
        audio_features = np.random.randn(128).astype(np.float64)
        embedding = np.random.randn(512).astype(np.float64)
        
        # Set with short TTL
        cache = EmbeddingCache(max_size=3, ttl_seconds=0.1)
        await cache.set(audio_features, embedding, 0.001)
        
        # Should be in cache immediately
        result = await cache.get(audio_features)
        assert result is not None
        
        # Wait for expiration
        await asyncio.sleep(0.2)
        
        # Should be expired
        result = await cache.get(audio_features)
        assert result is None
    
    @pytest.mark.asyncio
    async def test_cache_lru_eviction(self):
        """Test LRU eviction when cache is full."""
        # Fill cache
        for i in range(4):
            audio_features = np.random.randn(128).astype(np.float64)
            embedding = np.random.randn(512).astype(np.float64)
            await self.cache.set(audio_features, embedding, 0.001)
        
        # Cache should be at max size
        assert len(self.cache.cache) == 3
    
    @pytest.mark.asyncio
    async def test_cache_key_generation(self):
        """Test cache key generation consistency."""
        audio_features = np.random.randn(128).astype(np.float64)
        
        # Generate key twice
        key1 = self.cache._generate_key(audio_features, param1=1, param2="test")
        key2 = self.cache._generate_key(audio_features, param1=1, param2="test")
        
        assert key1 == key2
        
        # Different parameters should generate different keys
        key3 = self.cache._generate_key(audio_features, param1=2, param2="test")
        assert key1 != key3


class TestProcessingMetrics:
    """Test processing metrics collection."""
    
    def test_metrics_initialization(self):
        """Test metrics initialization."""
        metrics = ProcessingMetrics()
        assert metrics.start_time > 0
        assert metrics.end_time is None
        assert metrics.duration_ms is None
        assert metrics.cache_hit is False
        assert metrics.error_count == 0
        assert metrics.warnings_count == 0
    
    def test_metrics_finalization(self):
        """Test metrics finalization."""
        metrics = ProcessingMetrics()
        metrics.input_shape = (1, 128)
        metrics.output_shape = (512,)
        metrics.normalization_error = 0.001
        
        metrics.finalize()
        
        assert metrics.end_time is not None
        assert metrics.duration_ms is not None
        assert metrics.duration_ms >= 0
    
    def test_metrics_to_dict(self):
        """Test metrics serialization."""
        metrics = ProcessingMetrics()
        metrics.input_shape = (1, 128)
        metrics.output_shape = (512,)
        metrics.normalization_error = 0.001
        metrics.cache_hit = True
        metrics.error_count = 1
        metrics.warnings_count = 2
        metrics.finalize()
        
        data = metrics.to_dict()
        
        assert data['input_shape'] == (1, 128)
        assert data['output_shape'] == (512,)
        assert data['normalization_error'] == 0.001
        assert data['cache_hit'] is True
        assert data['error_count'] == 1
        assert data['warnings_count'] == 2
        assert 'duration_ms' in data


class TestQuantumEmbeddingExtractor:
    """Test quantum embedding extractor."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.extractor = QuantumEmbeddingExtractor(
            cache_size=100,
            max_workers=2,
            enable_caching=True
        )
    
    @pytest.mark.asyncio
    async def test_extractor_initialization(self):
        """Test extractor initialization."""
        # Should not be initialized yet
        assert not self.extractor._is_initialized
        
        # Initialize without models (should work)
        await self.extractor.initialize()
        assert self.extractor._is_initialized
    
    @pytest.mark.asyncio
    async def test_extractor_with_models(self):
        """Test extractor with pre-fitted models."""
        # Create temporary model files
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create mock models
            scaler_path = temp_path / "scaler.pkl"
            pca_path = temp_path / "pca.pkl"
            
            from sklearn.preprocessing import StandardScaler
            from sklearn.decomposition import PCA
            
            # Create real fitted models
            mock_scaler = StandardScaler()
            mock_scaler.fit(np.random.randn(100, 128))
            
            mock_pca = PCA(n_components=64)
            mock_pca.fit(np.random.randn(100, 128))
            
            # Save models
            with open(scaler_path, 'wb') as f:
                pickle.dump(mock_scaler, f)
            
            with open(pca_path, 'wb') as f:
                pickle.dump(mock_pca, f)
            
            # Create extractor with models
            extractor = QuantumEmbeddingExtractor(
                scaler_path=scaler_path,
                pca_path=pca_path,
                cache_size=100,
                max_workers=2,
                enable_caching=True
            )
            
            await extractor.initialize()
            assert extractor._is_initialized
            assert extractor.scaler is not None
            assert extractor.pca is not None
    
    @pytest.mark.asyncio
    async def test_extract_embeddings_basic(self):
        """Test basic embedding extraction."""
        await self.extractor.initialize()
        
        # Create test audio features
        audio_features = np.random.randn(1, 128).astype(np.float64)
        
        # Extract embeddings
        embedding, metrics = await self.extractor.extract_embeddings(audio_features)
        
        # Validate results
        assert embedding is not None
        assert isinstance(embedding, np.ndarray)
        assert embedding.ndim == 1
        assert len(embedding) > 0
        
        # Validate metrics
        assert metrics is not None
        assert metrics.input_shape == (1, 128)
        assert metrics.output_shape == embedding.shape
        assert metrics.duration_ms is not None
        assert metrics.duration_ms >= 0
    
    @pytest.mark.asyncio
    async def test_extract_embeddings_with_normalization(self):
        """Test embedding extraction with normalization."""
        await self.extractor.initialize()
        
        audio_features = np.random.randn(1, 128).astype(np.float64)
        
        # Extract with normalization
        embedding, metrics = await self.extractor.extract_embeddings(
            audio_features, normalize=True
        )
        
        # Check normalization
        norm = np.linalg.norm(embedding)
        assert norm == pytest.approx(1.0, abs=NORMALIZATION_TOLERANCE)
        assert metrics.normalization_error is not None
        assert metrics.normalization_error >= 0
    
    @pytest.mark.asyncio
    async def test_extract_embeddings_without_normalization(self):
        """Test embedding extraction without normalization."""
        await self.extractor.initialize()
        
        audio_features = np.random.randn(1, 128).astype(np.float64)
        
        # Extract without normalization
        embedding, metrics = await self.extractor.extract_embeddings(
            audio_features, normalize=False
        )
        
        # Should not be normalized
        norm = np.linalg.norm(embedding)
        assert norm != pytest.approx(1.0, abs=NORMALIZATION_TOLERANCE)
        assert metrics.normalization_error == 0.0
    
    @pytest.mark.asyncio
    async def test_extract_embeddings_cache(self):
        """Test embedding extraction with caching."""
        await self.extractor.initialize()
        
        audio_features = np.random.randn(1, 128).astype(np.float64)
        
        # First extraction (cache miss)
        embedding1, metrics1 = await self.extractor.extract_embeddings(audio_features)
        assert not metrics1.cache_hit
        
        # Second extraction (cache hit)
        embedding2, metrics2 = await self.extractor.extract_embeddings(audio_features)
        assert metrics2.cache_hit
        
        # Results should be identical
        np.testing.assert_array_equal(embedding1, embedding2)
    
    @pytest.mark.asyncio
    async def test_extract_embeddings_invalid_input(self):
        """Test embedding extraction with invalid input."""
        await self.extractor.initialize()
        
        # Non-numpy array
        with pytest.raises(ValidationError):
            await self.extractor.extract_embeddings([1, 2, 3])
        
        # Wrong shape
        with pytest.raises(ValidationError):
            await self.extractor.extract_embeddings(np.random.randn(128))
        
        # Non-finite values
        audio_features = np.random.randn(1, 128).astype(np.float64)
        audio_features[0, 0] = np.nan
        
        with pytest.raises(ValidationError):
            await self.extractor.extract_embeddings(audio_features)
        
        # Too many features
        large_features = np.random.randn(1, MAX_EMBEDDING_DIMENSION + 1)
        with pytest.raises(ValidationError):
            await self.extractor.extract_embeddings(large_features)
    
    @pytest.mark.asyncio
    async def test_extract_embeddings_not_initialized(self):
        """Test embedding extraction without initialization."""
        audio_features = np.random.randn(1, 128).astype(np.float64)
        
        with pytest.raises(EmbeddingExtractionError):
            await self.extractor.extract_embeddings(audio_features)
    
    @pytest.mark.asyncio
    async def test_get_metrics_summary(self):
        """Test metrics summary generation."""
        await self.extractor.initialize()
        
        # Perform some extractions
        for i in range(5):
            audio_features = np.random.randn(1, 128).astype(np.float64)
            await self.extractor.extract_embeddings(audio_features)
        
        # Get metrics summary
        summary = await self.extractor.get_metrics_summary()
        
        assert 'total_extractions' in summary
        assert 'duration_stats_ms' in summary
        assert 'normalization_error_stats' in summary
        assert 'error_counts' in summary
        assert summary['total_extractions'] == 5
    
    @pytest.mark.asyncio
    async def test_cleanup(self):
        """Test extractor cleanup."""
        await self.extractor.initialize()
        
        # Should not raise any exceptions
        await self.extractor.cleanup()


class TestErrorHandling:
    """Test error handling in embedding pipeline."""
    
    @pytest.mark.asyncio
    async def test_quantum_precision_validator(self):
        """Test quantum precision validator decorator."""
        from embedding_pipeline import quantum_precision_validator
        
        @quantum_precision_validator()
        def test_function(x):
            return x * 2
        
        # Valid input
        result = test_function(np.array([1.0, 2.0, 3.0]))
        np.testing.assert_array_equal(result, np.array([2.0, 4.0, 6.0]))
        
        # Invalid input (non-finite)
        with pytest.raises(EmbeddingExtractionError):
            test_function(np.array([1.0, np.nan, 3.0]))
    
    @pytest.mark.asyncio
    async def test_error_propagation(self):
        """Test error propagation through the pipeline."""
        extractor = QuantumEmbeddingExtractor()
        await extractor.initialize()
        
        # Create input that would cause processing errors
        audio_features = np.random.randn(1, 128).astype(np.float64)
        
        # Mock processing to raise an error
        with patch.object(extractor, '_process_features', side_effect=Exception("Processing error")):
            with pytest.raises(EmbeddingExtractionError):
                await extractor.extract_embeddings(audio_features)
    
    @pytest.mark.asyncio
    async def test_error_context_preservation(self):
        """Test that error context is preserved."""
        extractor = QuantumEmbeddingExtractor()
        await extractor.initialize()
        
        # Create input that would cause validation error
        with pytest.raises(ValidationError) as exc_info:
            await extractor.extract_embeddings(np.array([[np.nan]]))
        
        error = exc_info.value
        assert error.error_code == "NON_FINITE_FEATURES"
        assert "non-finite values" in str(error).lower()


class TestIntegration:
    """Integration tests for embedding pipeline."""
    
    @pytest.mark.asyncio
    async def test_full_pipeline_workflow(self):
        """Test complete embedding pipeline workflow."""
        extractor = QuantumEmbeddingExtractor(
            cache_size=100,
            max_workers=2,
            enable_caching=True
        )
        
        await extractor.initialize()
        
        # Process multiple audio features
        results = []
        audio_features_list = [np.random.randn(1, 128).astype(np.float64) for _ in range(5)]
        # Use duplicate features to guarantee cache hits
        features_to_process = audio_features_list + audio_features_list
        for audio_features in features_to_process:
            embedding, metrics = await extractor.extract_embeddings(audio_features)
            results.append((embedding, metrics))
        
        # Validate all results
        for embedding, metrics in results:
            assert embedding is not None
            assert embedding.ndim == 1
            assert len(embedding) > 0
            assert metrics.duration_ms >= 0
            assert metrics.input_shape == (1, 128)
            assert metrics.output_shape == embedding.shape
        
        # Check metrics summary
        summary = await extractor.get_metrics_summary()
        assert summary['total_extractions'] == 10
        assert summary['cache_hit_rate'] > 0  # Some should be cached
        
        await extractor.cleanup()
    
    @pytest.mark.asyncio
    async def test_concurrent_processing(self):
        """Test concurrent embedding extraction."""
        extractor = QuantumEmbeddingExtractor(
            cache_size=100,
            max_workers=4,
            enable_caching=True
        )
        
        await extractor.initialize()
        
        # Create multiple audio features
        audio_features_list = [
            np.random.randn(1, 128).astype(np.float64) for _ in range(20)
        ]
        
        # Process concurrently
        tasks = [
            extractor.extract_embeddings(features) 
            for features in audio_features_list
        ]
        
        results = await asyncio.gather(*tasks)
        
        # Validate all results
        for embedding, metrics in results:
            assert embedding is not None
            assert embedding.ndim == 1
            assert metrics.duration_ms >= 0
        
        await extractor.cleanup()


if __name__ == "__main__":
    pytest.main([__file__, "-v"]) 