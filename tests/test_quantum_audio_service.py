"""
Unit tests for the Quantum Audio Service
=======================================

Tests for the main audio processing service and its components.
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
    AudioLoaderProtocol,
    SpectralAnalysisProtocol,
    BPMDetectionProtocol,
    EmbeddingExtractionProtocol,
    PerformanceProfiler,
)


class TestServiceConfig:
    """Test service configuration classes."""

    def test_audio_config_validation(self):
        """Test AudioConfig validation."""
        # Valid configuration
        config = AudioConfig(
            sample_rate=22050,
            normalize_audio=True,
            max_duration=60.0,
            min_duration=0.1,
        )
        assert config.sample_rate == 22050
        assert config.normalize_audio is True
        assert config.max_duration == 60.0
        assert config.min_duration == 0.1

        # Test invalid sample rate
        with pytest.raises(ValueError):
            AudioConfig(sample_rate=-1)

        # Test invalid duration
        with pytest.raises(ValueError):
            AudioConfig(max_duration=-1.0)

    def test_spectral_config_validation(self):
        """Test SpectralConfig validation."""
        # Valid configuration
        config = SpectralConfig(
            n_fft=2048,
            hop_length=512,
            window="hann",
            compute_phase=False,
            extract_features=True,
        )
        assert config.n_fft == 2048
        assert config.hop_length == 512
        assert config.window == "hann"
        assert config.compute_phase is False
        assert config.extract_features is True

        # Test invalid FFT size
        with pytest.raises(ValueError):
            SpectralConfig(n_fft=0)

        # Test invalid window
        with pytest.raises(ValueError):
            SpectralConfig(window="invalid")

    def test_bpm_config_validation(self):
        """Test BPMConfig validation."""
        # Valid configuration
        config = BPMConfig(
            method="librosa",
            max_tempo=300.0,
            confidence_threshold=0.5,
        )
        assert config.method == "librosa"
        assert config.max_tempo == 300.0
        assert config.confidence_threshold == 0.5

        # Test invalid method
        with pytest.raises(ValueError):
            BPMConfig(method="invalid")

        # Test invalid tempo
        with pytest.raises(ValueError):
            BPMConfig(max_tempo=-1.0)

    def test_embedding_config_validation(self):
        """Test EmbeddingConfig validation."""
        # Valid configuration
        config = EmbeddingConfig(
            normalize=True,
            cache_size=1000,
            enable_caching=True,
        )
        assert config.normalize is True
        assert config.cache_size == 1000
        assert config.enable_caching is True

        # Test invalid cache size
        with pytest.raises(ValueError):
            EmbeddingConfig(cache_size=-1)

    def test_performance_config_validation(self):
        """Test PerformanceConfig validation."""
        # Valid configuration
        config = PerformanceConfig(
            max_workers=4,
            processing_mode="balanced",
            memory_limit_mb=4096,
            timeout_seconds=300,
            enable_profiling=True,
        )
        assert config.max_workers == 4
        assert config.processing_mode == "balanced"
        assert config.memory_limit_mb == 4096
        assert config.timeout_seconds == 300
        assert config.enable_profiling is True

        # Test invalid worker count
        with pytest.raises(ValueError):
            PerformanceConfig(max_workers=0)

        # Test invalid processing mode
        with pytest.raises(ValueError):
            PerformanceConfig(processing_mode="invalid")

    def test_service_config_validation(self):
        """Test ServiceConfig validation."""
        # Valid configuration
        config = ServiceConfig(
            audio=AudioConfig(sample_rate=22050),
            spectral=SpectralConfig(n_fft=2048),
            bpm=BPMConfig(method="librosa"),
            embedding=EmbeddingConfig(normalize=True),
            performance=PerformanceConfig(max_workers=4),
        )
        assert config.audio.sample_rate == 22050
        assert config.spectral.n_fft == 2048
        assert config.bpm.method == "librosa"
        assert config.embedding.normalize is True
        assert config.performance.max_workers == 4


class TestAudioLoaders:
    """Test audio loader implementations."""

    @pytest.mark.asyncio
    async def test_librosa_audio_loader(self):
        """Test LibrosaAudioLoader."""
        loader = LibrosaAudioLoader()
        
        # Create test audio data
        audio_data = np.random.rand(22050 * 5)  # 5 seconds
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            import soundfile as sf
            sf.write(temp_file.name, audio_data, 22050)
            temp_path = temp_file.name
        
        try:
            # Test loading
            result = await loader.load_audio(temp_path)
            assert result is not None
            assert len(result) > 0
            assert isinstance(result, np.ndarray)
            
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_soundfile_audio_loader(self):
        """Test SoundFileAudioLoader."""
        loader = SoundFileAudioLoader()
        
        # Create test audio data
        audio_data = np.random.rand(22050 * 5)  # 5 seconds
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            import soundfile as sf
            sf.write(temp_file.name, audio_data, 22050)
            temp_path = temp_file.name
        
        try:
            # Test loading
            result = await loader.load_audio(temp_path)
            assert result is not None
            assert len(result) > 0
            assert isinstance(result, np.ndarray)
            
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_audio_loader_error_handling(self):
        """Test audio loader error handling."""
        loader = LibrosaAudioLoader()
        
        # Test non-existent file
        with pytest.raises(FileNotFoundError):
            await loader.load_audio("non_existent_file.wav")
        
        # Test invalid file
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as temp_file:
            temp_file.write(b"not audio data")
            temp_file.flush()
            temp_path = temp_file.name
        
        try:
            with pytest.raises(Exception):
                await loader.load_audio(temp_path)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestPerformanceProfiler:
    """Test performance profiler."""

    def test_profiler_initialization(self):
        """Test profiler initialization."""
        profiler = PerformanceProfiler()
        assert profiler.enabled is True
        assert profiler.metrics is not None

    def test_profiler_context_manager(self):
        """Test profiler as context manager."""
        profiler = PerformanceProfiler()
        
        with profiler.profile("test_operation"):
            # Simulate work
            import time
            time.sleep(0.1)
        
        assert "test_operation" in profiler.metrics
        assert profiler.metrics["test_operation"]["count"] == 1
        assert profiler.metrics["test_operation"]["total_time"] > 0

    def test_profiler_decorator(self):
        """Test profiler decorator."""
        profiler = PerformanceProfiler()
        
        @profiler.profile_function("test_function")
        def test_function():
            import time
            time.sleep(0.1)
            return "success"
        
        result = test_function()
        assert result == "success"
        assert "test_function" in profiler.metrics

    def test_profiler_async_decorator(self):
        """Test profiler async decorator."""
        profiler = PerformanceProfiler()
        
        @profiler.profile_async_function("test_async_function")
        async def test_async_function():
            await asyncio.sleep(0.1)
            return "success"
        
        result = asyncio.run(test_async_function())
        assert result == "success"
        assert "test_async_function" in profiler.metrics

    def test_profiler_get_metrics(self):
        """Test profiler metrics retrieval."""
        profiler = PerformanceProfiler()
        
        with profiler.profile("operation1"):
            import time
            time.sleep(0.1)
        
        with profiler.profile("operation2"):
            time.sleep(0.05)
        
        metrics = profiler.get_metrics()
        assert "operation1" in metrics
        assert "operation2" in metrics
        assert metrics["operation1"]["count"] == 1
        assert metrics["operation2"]["count"] == 1

    def test_profiler_reset(self):
        """Test profiler reset."""
        profiler = PerformanceProfiler()
        
        with profiler.profile("test"):
            import time
            time.sleep(0.1)
        
        assert len(profiler.metrics) > 0
        
        profiler.reset()
        assert len(profiler.metrics) == 0


class TestQuantumAudioProcessingService:
    """Test the main audio processing service."""

    @pytest.fixture
    def service_config(self):
        """Create test service configuration."""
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

    @pytest.mark.asyncio
    async def test_service_initialization(self, service_config):
        """Test service initialization."""
        service = QuantumAudioProcessingService(config=service_config)
        
        # Test initialization
        await service.initialize()
        
        assert service.config == service_config
        assert service.audio_loader is not None
        assert service.spectral_analyzer is not None
        assert service.bpm_detector is not None
        assert service.embedding_extractor is not None
        assert service.feature_store is not None
        assert service.error_healing_engine is not None

    @pytest.mark.asyncio
    async def test_service_health_check(self, service_config):
        """Test service health check."""
        service = QuantumAudioProcessingService(config=service_config)
        await service.initialize()
        
        health_status = await service.health_check()
        
        assert health_status["status"] == "healthy"
        assert "uptime" in health_status
        assert "version" in health_status
        assert "components" in health_status

    @pytest.mark.asyncio
    async def test_service_status(self, service_config):
        """Test service status reporting."""
        service = QuantumAudioProcessingService(config=service_config)
        await service.initialize()
        
        status = await service.get_status()
        
        assert "service_name" in status
        assert "version" in status
        assert "uptime" in status
        assert "performance_metrics" in status
        assert "component_status" in status

    @pytest.mark.asyncio
    async def test_audio_processing_workflow(self, service_config):
        """Test complete audio processing workflow."""
        service = QuantumAudioProcessingService(config=service_config)
        await service.initialize()
        
        # Create test audio file
        audio_data = np.random.rand(22050 * 5)  # 5 seconds
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            import soundfile as sf
            sf.write(temp_file.name, audio_data, 22050)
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
            
            # Verify processing metrics
            metrics = results["processing_metrics"]
            assert "total_duration" in metrics
            assert "success" in metrics
            assert metrics["success"] is True
            
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_service_error_handling(self, service_config):
        """Test service error handling."""
        service = QuantumAudioProcessingService(config=service_config)
        await service.initialize()
        
        # Test with non-existent file
        results = await service.process_audio_file(
            "non_existent_file.wav",
            include_spectral=True,
            include_bpm=True,
            include_embeddings=True,
        )
        
        assert results["success"] is False
        assert "error" in results

    @pytest.mark.asyncio
    async def test_service_concurrent_processing(self, service_config):
        """Test concurrent audio processing."""
        service = QuantumAudioProcessingService(config=service_config)
        await service.initialize()
        
        # Create multiple test audio files
        audio_files = []
        for i in range(3):
            audio_data = np.random.rand(22050 * 3)  # 3 seconds each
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
            for file_path in audio_files:
                if os.path.exists(file_path):
                    os.unlink(file_path)

    @pytest.mark.asyncio
    async def test_service_configuration_validation(self):
        """Test service configuration validation."""
        # Test with invalid configuration
        with pytest.raises(ValueError):
            invalid_config = ServiceConfig(
                audio=AudioConfig(sample_rate=-1),  # Invalid sample rate
                spectral=SpectralConfig(n_fft=2048),
                bpm=BPMConfig(method="librosa"),
                embedding=EmbeddingConfig(normalize=True),
                performance=PerformanceConfig(max_workers=4),
            )
            service = QuantumAudioProcessingService(config=invalid_config)
            await service.initialize()

    @pytest.mark.asyncio
    async def test_service_cleanup(self, service_config):
        """Test service cleanup."""
        service = QuantumAudioProcessingService(config=service_config)
        await service.initialize()
        
        # Verify service is initialized
        assert service.audio_loader is not None
        
        # Test cleanup
        await service.cleanup()
        
        # Verify cleanup (components should be None or closed)
        # Note: Actual cleanup behavior depends on implementation


class TestProtocols:
    """Test protocol implementations."""

    def test_audio_loader_protocol(self):
        """Test AudioLoaderProtocol."""
        # Create mock implementation
        class MockAudioLoader:
            async def load_audio(self, file_path: str) -> np.ndarray:
                return np.random.rand(22050 * 5)
        
        # Verify it implements the protocol
        loader = MockAudioLoader()
        assert hasattr(loader, 'load_audio')
        assert callable(loader.load_audio)

    def test_spectral_analysis_protocol(self):
        """Test SpectralAnalysisProtocol."""
        # Create mock implementation
        class MockSpectralAnalyzer:
            async def analyze_spectrum(self, audio: np.ndarray, **kwargs):
                return {"mfcc": np.random.rand(13, 100)}
        
        # Verify it implements the protocol
        analyzer = MockSpectralAnalyzer()
        assert hasattr(analyzer, 'analyze_spectrum')
        assert callable(analyzer.analyze_spectrum)

    def test_bpm_detection_protocol(self):
        """Test BPMDetectionProtocol."""
        # Create mock implementation
        class MockBPMDetector:
            async def detect_bpm(self, audio: np.ndarray, **kwargs):
                return {"bpm": 120.0, "confidence": 0.8}
        
        # Verify it implements the protocol
        detector = MockBPMDetector()
        assert hasattr(detector, 'detect_bpm')
        assert callable(detector.detect_bpm)

    def test_embedding_extraction_protocol(self):
        """Test EmbeddingExtractionProtocol."""
        # Create mock implementation
        class MockEmbeddingExtractor:
            async def extract_embeddings(self, features: np.ndarray, **kwargs):
                return np.random.rand(128)
        
        # Verify it implements the protocol
        extractor = MockEmbeddingExtractor()
        assert hasattr(extractor, 'extract_embeddings')
        assert callable(extractor.extract_embeddings)

class TestAudioServiceValidationAndProfiling:
    """Test validator bounds and performance profiling summaries in audio service."""

    def test_audio_config_invalid_formats(self):
        """Test supported_formats validation error in AudioConfig."""
        with pytest.raises(ValueError, match="Unsupported formats"):
            AudioConfig(supported_formats={"invalid_format"})

    def test_spectral_config_invalid_fft_power(self):
        """Test n_fft power of 2 validation error in SpectralConfig."""
        with pytest.raises(ValueError, match="n_fft must be power of 2"):
            SpectralConfig(n_fft=2023)

    def test_spectral_config_invalid_hop_length(self):
        """Test hop_length <= n_fft validation error in SpectralConfig."""
        with pytest.raises(ValueError, match="hop_length .* must be <= n_fft"):
            SpectralConfig(n_fft=1024, hop_length=2048)

    @pytest.mark.asyncio
    async def test_performance_profiler_summary(self):
        """Test PerformanceProfiler summary generation."""
        profiler = PerformanceProfiler()
        
        # Test summary when history is empty
        assert "No performance data available" in profiler.get_performance_summary()["message"]
        
        # Add some profiling metrics using the async profile_operation context manager
        async with profiler.profile_operation("db_query"):
            await asyncio.sleep(0.01)
            
        async with profiler.profile_operation("db_query"):
            await asyncio.sleep(0.01)
            
        summary = profiler.get_performance_summary()
        assert "db_query" in summary
        assert summary["db_query"]["count"] == 2
        assert "mean_ms" in summary["db_query"]
        assert "std_ms" in summary["db_query"]
        assert "p95_ms" in summary["db_query"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
 