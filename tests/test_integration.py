"""
Integration tests for the Quantum Audio Processing System
=======================================================

Tests for system-wide workflows and component interactions.
"""

import pytest
import asyncio
import numpy as np
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from typing import Dict, Any

# Import the components to test
from embedding_pipeline import (
    QuantumEmbeddingExtractor,
    ProcessingMetrics,
    EmbeddingCache,
    QuantumNormalizer,
)
from async_audio_analyzers import (
    QuantumSpectralAnalyzer,
    QuantumBPMDetector,
    SpectralFeatures,
    BPMResult,
    AudioCache,
    AudioAnalysisMetrics,
)
from error_healing_framework import (
    ErrorHealingEngine,
    ErrorContext,
    ErrorClassifier,
    RetryConfig,
    CircuitBreaker,
    RecoveryStrategy,
    quantum_error_healing,
)
from quantum_audio_service import (
    QuantumAudioProcessingService,
    ServiceConfig,
    AudioConfig,
    SpectralConfig,
    BPMConfig,
    EmbeddingConfig,
    PerformanceConfig,
    LibrosaAudioLoader,
    SoundFileAudioLoader,
)
from quantum_feature_store import (
    QuantumFeatureStore,
    FeatureMetadata,
    SearchQuery,
    SearchResult,
    FeatureType,
    SQLiteFeatureStorage,
    FAISSVectorIndex,
)


class TestSystemIntegration:
    """Test complete system workflows."""

    @pytest.fixture
    def service_config(self):
        """Create a test service configuration."""
        return ServiceConfig(
            audio=AudioConfig(
                sample_rate=22050,
                normalize_audio=True,
                max_duration=60.0,
                min_duration=0.1,
            ),
            spectral=SpectralConfig(
                n_fft=2048,
                hop_length=512,
                window="hann",
                compute_phase=False,
                extract_features=True,
            ),
            bpm=BPMConfig(
                method="librosa",
                max_tempo=300.0,
                confidence_threshold=0.5,
            ),
            embedding=EmbeddingConfig(
                normalize=True,
                cache_size=100,
                enable_caching=True,
            ),
            performance=PerformanceConfig(
                max_workers=2,
                processing_mode="balanced",
                memory_limit_mb=1024,
                timeout_seconds=60,
                enable_profiling=True,
            ),
        )

    @pytest.fixture
    def mock_audio_data(self):
        """Create mock audio data for testing."""
        # Generate synthetic audio data
        sample_rate = 22050
        duration = 5.0  # 5 seconds
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        # Create a simple sine wave with periodic amplitude modulation (beat envelope)
        beat_frequency = 2.0  # 2 Hz beat (120 BPM)
        envelope = 0.5 * (1 + np.sin(2 * np.pi * beat_frequency * t))
        audio = envelope * (np.sin(2 * np.pi * 440 * t) + 0.5 * np.sin(2 * np.pi * 880 * t))
        return audio, sample_rate

    @pytest.mark.asyncio
    async def test_complete_audio_processing_workflow(self, service_config, mock_audio_data):
        """Test the complete audio processing workflow."""
        audio_data, sample_rate = mock_audio_data
        
        # Initialize service
        service = QuantumAudioProcessingService(config=service_config)
        await service.initialize()
        
        # Create temporary audio file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            import soundfile as sf
            sf.write(temp_file.name, audio_data, sample_rate)
            temp_path = temp_file.name
        
        try:
            # Process audio file
            results = await service.process_audio_file(
                temp_path,
                include_spectral=True,
                include_bpm=True,
                include_embeddings=True,
            )
            
            # Verify results structure
            assert results["success"] is True
            assert "spectral_result" in results
            assert "bpm_result" in results
            assert "embeddings" in results
            assert "processing_metrics" in results
            
            # Verify spectral analysis
            spectral = results["spectral_result"]
            assert isinstance(spectral, dict)
            assert "mfcc" in spectral
            assert "spectral_centroid" in spectral
            assert "spectral_rolloff" in spectral
            
            # Verify BPM detection
            bpm = results["bpm_result"]
            assert isinstance(bpm, dict)
            assert "bpm" in bpm
            assert "confidence" in bpm
            assert 60 <= bpm["bpm"] <= 200  # Reasonable BPM range
            
            # Verify embeddings
            embeddings = results["embeddings"]
            assert isinstance(embeddings, dict)
            assert "vector" in embeddings
            assert len(embeddings["vector"]) > 0
            
            # Verify metrics
            metrics = results["processing_metrics"]
            assert isinstance(metrics, dict)
            assert "total_duration" in metrics
            assert "success" in metrics
            
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_error_healing_integration(self, service_config):
        """Test error healing integration with audio processing."""
        # Create error healing engine
        healing_engine = ErrorHealingEngine()
        
        # Register fallback strategies
        healing_engine.register_fallback_strategy(
            "audio_processing",
            RecoveryStrategy.FALLBACK,
            lambda: {"success": False, "error": "fallback_used"}
        )
        
        # Test error healing with failing operation
        @quantum_error_healing(healing_engine)
        async def failing_operation():
            raise ValueError("Simulated error")
        
        # Should return fallback result
        result = await failing_operation()
        assert result["success"] is False
        assert result["error"] == "fallback_used"

    @pytest.mark.asyncio
    async def test_feature_store_integration(self, mock_audio_data):
        """Test feature store integration with audio processing."""
        audio_data, sample_rate = mock_audio_data
        
        # Initialize feature store
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as temp_db:
            db_path = temp_db.name
        
        try:
            storage = SQLiteFeatureStorage(db_path)
            vector_index = FAISSVectorIndex(dimension=512)
            feature_store = QuantumFeatureStore(storage, vector_index)
            await feature_store.initialize()
            
            # Create mock feature vector
            feature_vector = np.random.rand(512).astype(np.float32)
            metadata = FeatureMetadata(
                source_file="test_audio.wav",
                duration=5.0,
                sample_rate=22050,
                feature_type=FeatureType.EMBEDDING,
            )
            
            # Store feature
            feature_id = await feature_store.store_feature(
                feature_vector,
                metadata=metadata,
                feature_type=FeatureType.EMBEDDING,
            )
            
            assert feature_id is not None
            
            # Search for similar features
            query = SearchQuery(
                vector=feature_vector,
                top_k=5,
                similarity_threshold=0.8,
            )
            
            results = await feature_store.search_similar(query)
            assert len(results) > 0
            
        finally:
            # Clean up
            if os.path.exists(db_path):
                os.unlink(db_path)

    @pytest.mark.asyncio
    async def test_caching_integration(self, service_config):
        """Test caching integration across components."""
        # Test embedding cache
        embedding_cache = EmbeddingCache(max_size=100, ttl=3600)
        
        # Test audio cache
        audio_cache = AudioCache(max_size=50, ttl=1800)
        
        # Test cache operations
        test_data = np.random.rand(512).astype(np.float32)
        cache_key = "test_key"
        
        # Store in embedding cache
        embedding_cache.put(cache_key, test_data)
        cached_data = embedding_cache.get(cache_key)
        assert cached_data is not None
        assert np.array_equal(cached_data, test_data)
        
        # Store in audio cache
        audio_cache.put(cache_key, {"data": test_data})
        cached_audio = audio_cache.get(cache_key)
        assert cached_audio is not None
        assert "data" in cached_audio

    @pytest.mark.asyncio
    async def test_performance_profiling_integration(self, service_config):
        """Test performance profiling integration."""
        service = QuantumAudioProcessingService(config=service_config)
        await service.initialize()
        
        # Enable profiling
        service.config.performance.enable_profiling = True
        
        # Create mock audio data
        audio_data = np.random.rand(22050 * 5)  # 5 seconds at 22050 Hz
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            import soundfile as sf
            sf.write(temp_file.name, audio_data, 22050)
            temp_path = temp_file.name
        
        try:
            # Process with profiling
            results = await service.process_audio_file(
                temp_path,
                include_spectral=True,
                include_bpm=True,
                include_embeddings=True,
            )
            
            # Verify profiling data
            assert "processing_metrics" in results
            metrics = results["processing_metrics"]
            assert "total_duration" in metrics
            assert metrics["total_duration"] > 0
            
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_concurrent_processing(self, service_config):
        """Test concurrent audio processing."""
        service = QuantumAudioProcessingService(config=service_config)
        await service.initialize()
        
        # Create multiple mock audio files
        audio_files = []
        for i in range(3):
            audio_data = np.random.rand(22050 * 2)  # 2 seconds each
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                import soundfile as sf
                sf.write(temp_file.name, audio_data, 22050)
                audio_files.append(temp_file.name)
        
        try:
            # Process files concurrently
            tasks = [
                service.process_audio_file(
                    file_path,
                    include_spectral=True,
                    include_bpm=True,
                    include_embeddings=True,
                )
                for file_path in audio_files
            ]
            
            results = await asyncio.gather(*tasks)
            
            # Verify all results
            for result in results:
                assert result["success"] is True
                assert "spectral_result" in result
                assert "bpm_result" in result
                assert "embeddings" in result
                
        finally:
            # Clean up
            for file_path in audio_files:
                if os.path.exists(file_path):
                    os.unlink(file_path)

    @pytest.mark.asyncio
    async def test_error_recovery_scenarios(self, service_config):
        """Test various error recovery scenarios."""
        healing_engine = ErrorHealingEngine()
        
        # Test retry strategy
        retry_count = 0
        
        @quantum_error_healing(healing_engine)
        async def flaky_operation():
            nonlocal retry_count
            retry_count += 1
            if retry_count < 3:
                raise RuntimeError("Temporary failure")
            return {"success": True, "attempts": retry_count}
        
        result = await flaky_operation()
        assert result["success"] is True
        assert result["attempts"] == 3
        
        # Test circuit breaker
        circuit_breaker = healing_engine.get_circuit_breaker("test_circuit")
        
        # Trigger circuit breaker
        for _ in range(5):
            retry_count = -10
            try:
                await flaky_operation()
            except Exception:
                pass
        
        # Circuit should be open
        assert circuit_breaker.state == "open"

    @pytest.mark.asyncio
    async def test_configuration_validation(self):
        """Test configuration validation and loading."""
        # Test valid configuration
        valid_config = ServiceConfig(
            audio=AudioConfig(sample_rate=22050),
            spectral=SpectralConfig(n_fft=2048),
            bpm=BPMConfig(method="librosa"),
            embedding=EmbeddingConfig(normalize=True),
            performance=PerformanceConfig(max_workers=4),
        )
        
        assert valid_config.audio.sample_rate == 22050
        assert valid_config.spectral.n_fft == 2048
        assert valid_config.bpm.method == "librosa"
        assert valid_config.embedding.normalize is True
        assert valid_config.performance.max_workers == 4
        
        # Test invalid configuration
        with pytest.raises(ValueError):
            ServiceConfig(
                audio=AudioConfig(sample_rate=-1),  # Invalid sample rate
                spectral=SpectralConfig(n_fft=2048),
                bpm=BPMConfig(method="librosa"),
                embedding=EmbeddingConfig(normalize=True),
                performance=PerformanceConfig(max_workers=4),
            )


class TestComponentInteraction:
    """Test interactions between specific components."""

    @pytest.mark.asyncio
    async def test_spectral_analyzer_with_embedding_extractor(self):
        """Test spectral analyzer feeding into embedding extractor."""
        # Initialize components
        spectral_analyzer = QuantumSpectralAnalyzer()
        embedding_extractor = QuantumEmbeddingExtractor()
        await embedding_extractor.initialize()
        
        # Create mock audio data
        audio_data = np.random.rand(22050 * 3)  # 3 seconds
        
        # Analyze spectrum
        spectral_features = await spectral_analyzer.analyze_spectrum(
            audio_data,
            sample_rate=22050,
            extract_features=True,
        )
        
        # Extract embeddings from spectral features
        mfcc_features = spectral_features.mfcc.flatten()  # Flatten for embedding
        
        # Mock the embedding extraction (since we don't have real models)
        with patch.object(embedding_extractor, '_load_pipeline'):
            embedding_extractor.scaler = Mock()
            embedding_extractor.pca = Mock()
            embedding_extractor.scaler.transform.return_value = mfcc_features.reshape(1, -1)
            embedding_extractor.pca.transform.return_value = np.random.rand(1, 128)
            
            embeddings, metrics = await embedding_extractor.extract_embeddings(
                mfcc_features.reshape(1, -1),
                normalize=True,
            )
            
            assert len(embeddings) > 0
            assert isinstance(metrics, ProcessingMetrics)

    @pytest.mark.asyncio
    async def test_bpm_detector_with_spectral_analyzer(self):
        """Test BPM detector using spectral analysis results."""
        # Initialize components
        spectral_analyzer = QuantumSpectralAnalyzer()
        bpm_detector = QuantumBPMDetector()
        
        # Create mock audio data
        audio_data = np.random.rand(22050 * 5)  # 5 seconds
        
        # Analyze spectrum
        spectral_features = await spectral_analyzer.analyze_spectrum(
            audio_data,
            sample_rate=22050,
            extract_features=True,
        )
        
        # Detect BPM using spectral features
        bpm_result = await bpm_detector.detect_bpm(
            audio_data,
            sample_rate=22050,
            spectral_features=spectral_features,
        )
        
        assert isinstance(bpm_result, BPMResult)
        assert bpm_result.bpm > 0
        assert 0 <= bpm_result.confidence <= 1

    @pytest.mark.asyncio
    async def test_feature_store_with_embedding_pipeline(self):
        """Test feature store integration with embedding pipeline."""
        # Initialize components
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as temp_db:
            db_path = temp_db.name
        
        try:
            storage = SQLiteFeatureStorage(db_path)
            vector_index = FAISSVectorIndex(dimension=512)
            feature_store = QuantumFeatureStore(storage, vector_index)
            await feature_store.initialize()
            
            # Create mock embedding extractor
            embedding_extractor = QuantumEmbeddingExtractor()
            await embedding_extractor.initialize()
            
            # Mock embedding extraction
            with patch.object(embedding_extractor, '_load_pipeline'):
                embedding_extractor.scaler = Mock()
                embedding_extractor.pca = Mock()
                mock_embedding = np.random.rand(512).astype(np.float32)
                embedding_extractor.scaler.transform.return_value = np.random.rand(1, 13)
                embedding_extractor.pca.transform.return_value = mock_embedding.reshape(1, -1)
                
                # Extract embeddings
                test_features = np.random.rand(1, 13)
                embeddings, metrics = await embedding_extractor.extract_embeddings(
                    test_features,
                    normalize=True,
                )
                
                # Store in feature store
                metadata = FeatureMetadata(
                    source_file="test_audio.wav",
                    duration=3.0,
                    sample_rate=22050,
                    feature_type=FeatureType.EMBEDDING,
                )
                
                feature_id = await feature_store.store_feature(
                    embeddings,
                    metadata=metadata,
                    feature_type=FeatureType.EMBEDDING,
                )
                
                assert feature_id is not None
                
                # Search for similar features
                query = SearchQuery(
                    vector=embeddings,
                    top_k=5,
                    similarity_threshold=0.5,
                )
                
                results = await feature_store.search_similar(query)
                assert len(results) > 0
                
        finally:
            if os.path.exists(db_path):
                os.unlink(db_path)

    @pytest.mark.asyncio
    async def test_text_to_audio_similarity(self):
        """Test cross-modal text-to-audio query similarity search."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as temp_db:
            db_path = temp_db.name
        
        try:
            # Initialize feature store with 512 dimensions
            storage = SQLiteFeatureStorage(db_path)
            vector_index = FAISSVectorIndex(dimension=512)
            feature_store = QuantumFeatureStore(storage, vector_index)
            await feature_store.initialize()
            
            # Initialize embedding extractor
            embedding_extractor = QuantumEmbeddingExtractor()
            await embedding_extractor.initialize()
            
            # Generate mock audio embedding (512 dimensions)
            audio_vector = np.random.rand(512).astype(np.float32)
            # Normalize it
            audio_vector = audio_vector / np.linalg.norm(audio_vector)
            
            # Store in feature store
            metadata = FeatureMetadata(
                source_file="electronic_beat.wav",
                duration=4.5,
                sample_rate=48000,
                feature_type=FeatureType.EMBEDDING,
                custom_attributes={"description": "energetic electronic beats"}
            )
            await feature_store.store_feature(
                audio_vector,
                metadata=metadata,
                feature_type=FeatureType.EMBEDDING
            )
            
            # Get text embedding for query
            text_query = "energetic electronic beats"
            query_vector = embedding_extractor.get_text_embedding(text_query)
            # Normalize query vector
            query_vector = query_vector / np.linalg.norm(query_vector)
            
            # Search for similar audio
            query = SearchQuery(
                vector=query_vector,
                top_k=1
            )
            search_results = await feature_store.search_similar(query)
            
            assert len(search_results) > 0
            assert search_results[0].metadata.source_file == "electronic_beat.wav"
            
        finally:
            if os.path.exists(db_path):
                os.unlink(db_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"]) 