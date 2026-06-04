"""
Unit tests for the Async Audio Analyzers
=======================================

Tests for quantum-precision spectral analysis and BPM detection.
"""

import asyncio
import tempfile
from pathlib import Path
from typing import Any, Dict
from unittest.mock import AsyncMock, Mock, patch

import numpy as np
import pytest

# Import the components to test
from async_audio_analyzers import (BPM_TOLERANCE, DEFAULT_SAMPLE_RATE,
                                   EPSILON_TOLERANCE, FREQUENCY_TOLERANCE,
                                   MAX_AUDIO_LENGTH, MAX_SAMPLE_RATE,
                                   MIN_AUDIO_LENGTH, MIN_SAMPLE_RATE,
                                   AudioAnalysisError, AudioAnalysisMetrics,
                                   AudioCache, AudioValidationError,
                                   BPMDetectionError, BPMResult,
                                   QuantumBPMDetector, QuantumSpectralAnalyzer,
                                   SpectralAnalysisError, SpectralFeatures)


class TestSpectralFeatures:
    """Test spectral features data structure."""
    
    def test_spectral_features_initialization(self):
        """Test spectral features initialization."""
        frequencies = np.linspace(0, 11025, 1025)
        magnitudes = np.random.randn(1025)
        
        features = SpectralFeatures(
            frequencies=frequencies,
            magnitudes=magnitudes,
            sample_rate=22050,
            n_fft=2048,
            hop_length=512
        )
        
        assert features.frequencies is frequencies
        assert features.magnitudes is magnitudes
        assert features.sample_rate == 22050
        assert features.n_fft == 2048
        assert features.hop_length == 512
    
    def test_spectral_features_validation(self):
        """Test spectral features validation."""
        # Valid features
        frequencies = np.linspace(0, 11025, 1025)
        magnitudes = np.random.randn(1025)
        
        features = SpectralFeatures(
            frequencies=frequencies,
            magnitudes=magnitudes,
            sample_rate=22050
        )
        
        # Invalid: different lengths
        with pytest.raises(SpectralAnalysisError):
            SpectralFeatures(
                frequencies=frequencies,
                magnitudes=np.random.randn(1024),  # Different length
                sample_rate=22050
            )
        
        # Invalid: non-finite values
        with pytest.raises(SpectralAnalysisError):
            SpectralFeatures(
                frequencies=frequencies,
                magnitudes=np.array([1.0, np.nan, 3.0, *magnitudes[3:]]),
                sample_rate=22050
            )
        
        # Invalid: frequency range
        with pytest.raises(SpectralAnalysisError):
            SpectralFeatures(
                frequencies=np.array([-1, 0, 1]),  # Negative frequency
                magnitudes=np.array([1, 1, 1]),
                sample_rate=22050
            )
    
    def test_spectral_features_to_dict(self):
        """Test spectral features serialization."""
        frequencies = np.linspace(0, 11025, 1025)
        magnitudes = np.random.randn(1025)
        
        features = SpectralFeatures(
            frequencies=frequencies,
            magnitudes=magnitudes,
            spectral_centroid=1000.0,
            spectral_bandwidth=500.0,
            spectral_rolloff=2000.0,
            zero_crossing_rate=0.1,
            sample_rate=22050,
            n_fft=2048,
            hop_length=512,
            computation_time_ms=50.0
        )
        
        data = features.to_dict()
        
        assert data['spectral_centroid'] == 1000.0
        assert data['spectral_bandwidth'] == 500.0
        assert data['spectral_rolloff'] == 2000.0
        assert data['zero_crossing_rate'] == 0.1
        assert data['sample_rate'] == 22050
        assert data['n_fft'] == 2048
        assert data['hop_length'] == 512
        assert data['computation_time_ms'] == 50.0


class TestBPMResult:
    """Test BPM result data structure."""
    
    def test_bpm_result_initialization(self):
        """Test BPM result initialization."""
        result = BPMResult(
            bpm=120.0,
            confidence=0.85,
            method='librosa',
            sample_rate=22050,
            computation_time_ms=100.0
        )
        
        assert result.bpm == 120.0
        assert result.confidence == 0.85
        assert result.method == 'librosa'
        assert result.sample_rate == 22050
        assert result.computation_time_ms == 100.0
    
    def test_bpm_result_validation(self):
        """Test BPM result validation."""
        # Valid BPM
        result = BPMResult(bpm=120.0, confidence=0.85)
        
        # Invalid BPM range
        with pytest.raises(BPMDetectionError):
            BPMResult(bpm=10.0, confidence=0.85)  # Too low
        
        with pytest.raises(BPMDetectionError):
            BPMResult(bpm=400.0, confidence=0.85)  # Too high
        
        # Invalid confidence range
        with pytest.raises(BPMDetectionError):
            BPMResult(bpm=120.0, confidence=1.5)  # Too high
        
        with pytest.raises(BPMDetectionError):
            BPMResult(bpm=120.0, confidence=-0.1)  # Too low
        
        # Non-finite values
        with pytest.raises(BPMDetectionError):
            BPMResult(bpm=np.nan, confidence=0.85)
        
        with pytest.raises(BPMDetectionError):
            BPMResult(bpm=120.0, confidence=np.inf)
    
    def test_bpm_result_to_dict(self):
        """Test BPM result serialization."""
        result = BPMResult(
            bpm=120.0,
            confidence=0.85,
            method='librosa',
            sample_rate=22050,
            computation_time_ms=100.0,
            tempo_stability=0.9,
            beat_consistency=0.8,
            onset_strength=0.7
        )
        
        data = result.to_dict()
        
        assert data['bpm'] == 120.0
        assert data['confidence'] == 0.85
        assert data['method'] == 'librosa'
        assert data['sample_rate'] == 22050
        assert data['computation_time_ms'] == 100.0
        assert data['tempo_stability'] == 0.9
        assert data['beat_consistency'] == 0.8
        assert data['onset_strength'] == 0.7


class TestAudioCache:
    """Test audio analysis cache."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.cache = AudioCache(max_size=3, ttl_seconds=1)
    
    @pytest.mark.asyncio
    async def test_cache_initialization(self):
        """Test cache initialization."""
        assert self.cache.max_size == 3
        assert self.cache.ttl_seconds == 1
        assert len(self.cache.cache) == 0
    
    @pytest.mark.asyncio
    async def test_cache_set_and_get(self):
        """Test basic cache set and get operations."""
        audio = np.random.randn(22050)  # 1 second at 22050 Hz
        result = SpectralFeatures(
            frequencies=np.linspace(0, 11025, 1025),
            magnitudes=np.random.randn(1025),
            sample_rate=22050
        )
        
        # Set cache
        await self.cache.set(audio, result, n_fft=2048, hop_length=512)
        
        # Get from cache
        cached_result = await self.cache.get(audio, n_fft=2048, hop_length=512)
        assert cached_result is not None
        assert isinstance(cached_result, SpectralFeatures)
    
    @pytest.mark.asyncio
    async def test_cache_miss(self):
        """Test cache miss behavior."""
        audio = np.random.randn(22050)
        
        # Try to get non-existent entry
        result = await self.cache.get(audio, n_fft=2048)
        assert result is None
    
    @pytest.mark.asyncio
    async def test_cache_ttl_expiration(self):
        """Test TTL expiration."""
        audio = np.random.randn(22050)
        result = SpectralFeatures(
            frequencies=np.linspace(0, 11025, 1025),
            magnitudes=np.random.randn(1025),
            sample_rate=22050
        )
        
        # Set with short TTL
        cache = AudioCache(max_size=3, ttl_seconds=0.1)
        await cache.set(audio, result, n_fft=2048)
        
        # Should be in cache immediately
        cached_result = await cache.get(audio, n_fft=2048)
        assert cached_result is not None
        
        # Wait for expiration
        await asyncio.sleep(0.2)
        
        # Should be expired
        cached_result = await cache.get(audio, n_fft=2048)
        assert cached_result is None
    
    @pytest.mark.asyncio
    async def test_cache_key_generation(self):
        """Test cache key generation consistency."""
        audio = np.random.randn(22050)
        
        # Generate key twice with same parameters
        key1 = self.cache._generate_key(audio, n_fft=2048, hop_length=512)
        key2 = self.cache._generate_key(audio, n_fft=2048, hop_length=512)
        
        assert key1 == key2
        
        # Different parameters should generate different keys
        key3 = self.cache._generate_key(audio, n_fft=1024, hop_length=512)
        assert key1 != key3


class TestAudioAnalysisMetrics:
    """Test audio analysis metrics collection."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.metrics = AudioAnalysisMetrics()
    
    def test_metrics_initialization(self):
        """Test metrics initialization."""
        assert self.metrics.total_operations == 0
        assert self.metrics.start_time > 0
        assert len(self.metrics.operation_times) == 0
        assert len(self.metrics.error_counts) == 0
    
    def test_record_operation(self):
        """Test operation recording."""
        self.metrics.record_operation("analyze_spectrum", 50.0, cache_hit=True)
        self.metrics.record_operation("detect_bpm", 100.0, cache_hit=False)
        
        assert self.metrics.total_operations == 2
        assert len(self.metrics.operation_times["analyze_spectrum"]) == 1
        assert len(self.metrics.operation_times["detect_bpm"]) == 1
        assert self.metrics.cache_hits["analyze_spectrum"] == 1
        assert self.metrics.cache_misses["detect_bpm"] == 1
    
    def test_record_error(self):
        """Test error recording."""
        self.metrics.record_error("analyze_spectrum", "ValidationError")
        self.metrics.record_error("detect_bpm", "BPMDetectionError")
        
        assert self.metrics.error_counts["analyze_spectrum_ValidationError"] == 1
        assert self.metrics.error_counts["detect_bpm_BPMDetectionError"] == 1
    
    def test_get_summary(self):
        """Test metrics summary generation."""
        # Record some operations
        self.metrics.record_operation("analyze_spectrum", 50.0, cache_hit=True)
        self.metrics.record_operation("analyze_spectrum", 60.0, cache_hit=False)
        self.metrics.record_operation("detect_bpm", 100.0, cache_hit=False)
        
        # Record some errors
        self.metrics.record_error("analyze_spectrum", "ValidationError")
        
        summary = self.metrics.get_summary()
        
        assert summary['total_operations'] == 3
        assert 'analyze_spectrum' in summary['operation_stats']
        assert 'detect_bpm' in summary['operation_stats']
        assert 'analyze_spectrum_ValidationError' in summary['error_summary']
        
        # Check cache stats
        cache_stats = summary['cache_stats']
        assert cache_stats['analyze_spectrum']['hit_rate'] == 0.5
        assert cache_stats['detect_bpm']['hit_rate'] == 0.0


class TestQuantumSpectralAnalyzer:
    """Test quantum spectral analyzer."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = QuantumSpectralAnalyzer(
            default_sample_rate=22050,
            default_n_fft=2048,
            default_hop_length=512,
            cache_size=100,
            max_workers=2,
            enable_caching=True
        )
    
    @pytest.mark.asyncio
    async def test_analyzer_initialization(self):
        """Test analyzer initialization."""
        assert self.analyzer.default_sample_rate == 22050
        assert self.analyzer.default_n_fft == 2048
        assert self.analyzer.default_hop_length == 512
        assert self.analyzer.max_workers == 2
        assert self.analyzer.enable_caching is True
    
    @pytest.mark.asyncio
    async def test_validate_audio_input_valid(self):
        """Test audio input validation with valid input."""
        audio = np.random.randn(22050)  # 1 second at 22050 Hz
        
        validated_audio, sample_rate = await self.analyzer._validate_audio_input(
            audio, sample_rate=22050
        )
        
        assert validated_audio is audio
        assert sample_rate == 22050
    
    @pytest.mark.asyncio
    async def test_validate_audio_input_invalid(self):
        """Test audio input validation with invalid input."""
        # Non-numpy array
        with pytest.raises(AudioValidationError):
            await self.analyzer._validate_audio_input([1, 2, 3])
        
        # Audio too short
        short_audio = np.random.randn(100)  # Less than MIN_AUDIO_LENGTH
        with pytest.raises(AudioValidationError):
            await self.analyzer._validate_audio_input(short_audio, sample_rate=22050)
        
        # Audio too long
        long_audio = np.random.randn(int(MAX_AUDIO_LENGTH * 22050) + 1000)
        with pytest.raises(AudioValidationError):
            await self.analyzer._validate_audio_input(long_audio, sample_rate=22050)
        
        # Invalid sample rate
        audio = np.random.randn(22050)
        with pytest.raises(AudioValidationError):
            await self.analyzer._validate_audio_input(audio, sample_rate=1000)
        
        # Non-finite values
        audio_with_nan = np.random.randn(22050)
        audio_with_nan[0] = np.nan
        with pytest.raises(AudioValidationError):
            await self.analyzer._validate_audio_input(audio_with_nan)
    
    @pytest.mark.asyncio
    async def test_analyze_spectrum_basic(self):
        """Test basic spectral analysis."""
        # Generate test audio
        sample_rate = 22050
        duration = 1.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio = 0.5 * np.sin(2 * np.pi * 440 * t) + 0.2 * np.random.randn(len(t))
        
        # Analyze spectrum
        features = await self.analyzer.analyze_spectrum(
            audio=audio,
            sample_rate=sample_rate,
            extract_features=True
        )
        
        # Validate results
        assert isinstance(features, SpectralFeatures)
        assert features.frequencies is not None
        assert features.magnitudes is not None
        assert len(features.frequencies) == len(features.magnitudes)
        assert features.sample_rate == sample_rate
        assert features.n_fft == 2048
        assert features.hop_length == 512
        assert features.computation_time_ms is not None
        assert features.computation_time_ms >= 0
    
    @pytest.mark.asyncio
    async def test_analyze_spectrum_with_cache(self):
        """Test spectral analysis with caching."""
        # Generate test audio
        audio = np.random.randn(22050)
        
        # First analysis (cache miss)
        features1 = await self.analyzer.analyze_spectrum(
            audio=audio,
            sample_rate=22050,
            n_fft=2048,
            hop_length=512
        )
        
        # Second analysis (cache hit)
        features2 = await self.analyzer.analyze_spectrum(
            audio=audio,
            sample_rate=22050,
            n_fft=2048,
            hop_length=512
        )
        
        # Results should be identical
        np.testing.assert_array_equal(features1.frequencies, features2.frequencies)
        np.testing.assert_array_equal(features1.magnitudes, features2.magnitudes)
    
    @pytest.mark.asyncio
    async def test_analyze_spectrum_with_phase(self):
        """Test spectral analysis with phase computation."""
        audio = np.random.randn(22050)
        
        features = await self.analyzer.analyze_spectrum(
            audio=audio,
            sample_rate=22050,
            compute_phase=True
        )
        
        assert features.phases is not None
        assert len(features.phases) == len(features.frequencies)
    
    @pytest.mark.asyncio
    async def test_analyze_spectrum_error_handling(self):
        """Test error handling in spectral analysis."""
        # Invalid audio
        with pytest.raises(AudioValidationError):
            await self.analyzer.analyze_spectrum(
                audio=np.array([np.nan]),
                sample_rate=22050
            )
        
        # Invalid parameters
        audio = np.random.randn(22050)
        with pytest.raises(AssertionError):
            await self.analyzer.analyze_spectrum(
                audio=audio,
                sample_rate=22050,
                n_fft=1000  # Not power of 2
            )
    
    @pytest.mark.asyncio
    async def test_cleanup(self):
        """Test analyzer cleanup."""
        # Should not raise any exceptions
        await self.analyzer.cleanup()


class TestQuantumBPMDetector:
    """Test quantum BPM detector."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.detector = QuantumBPMDetector(
            default_sample_rate=22050,
            cache_size=100,
            max_workers=2,
            enable_caching=True
        )
    
    @pytest.mark.asyncio
    async def test_detector_initialization(self):
        """Test detector initialization."""
        assert self.detector.default_sample_rate == 22050
        assert self.detector.max_workers == 2
        assert self.detector.enable_caching is True
    
    @pytest.mark.asyncio
    async def test_detect_bpm_basic(self):
        """Test basic BPM detection."""
        # Generate test audio with known tempo
        sample_rate = 22050
        duration = 5.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Create audio with 120 BPM (0.5 seconds per beat)
        beat_interval = 0.5
        audio = np.zeros_like(t)
        for i in range(0, len(t), int(beat_interval * sample_rate)):
            if i < len(audio):
                audio[i:i+1000] = 0.5  # Beat impulse
        
        # Add some noise
        audio += 0.1 * np.random.randn(len(audio))
        
        # Detect BPM
        result = await self.detector.detect_bpm(
            audio=audio,
            sample_rate=sample_rate,
            method='librosa'
        )
        
        # Validate results
        assert isinstance(result, BPMResult)
        assert 20.0 <= result.bpm <= 300.0
        assert 0.0 <= result.confidence <= 1.0
        assert result.method == 'librosa'
        assert result.sample_rate == sample_rate
        assert result.computation_time_ms is not None
        assert result.computation_time_ms >= 0
    
    @pytest.mark.asyncio
    async def test_detect_bpm_with_cache(self):
        """Test BPM detection with caching."""
        # Generate test audio
        audio = np.random.randn(22050)
        
        # First detection (cache miss)
        result1 = await self.detector.detect_bpm(
            audio=audio,
            sample_rate=22050,
            method='librosa'
        )
        
        # Second detection (cache hit)
        result2 = await self.detector.detect_bpm(
            audio=audio,
            sample_rate=22050,
            method='librosa'
        )
        
        # Results should be identical
        assert result1.bpm == result2.bpm
        assert result1.confidence == result2.confidence
    
    @pytest.mark.asyncio
    async def test_detect_bpm_invalid_method(self):
        """Test BPM detection with invalid method."""
        audio = np.random.randn(22050)
        
        with pytest.raises(BPMDetectionError):
            await self.detector.detect_bpm(
                audio=audio,
                sample_rate=22050,
                method='invalid_method'
            )
    
    @pytest.mark.asyncio
    async def test_detect_bpm_invalid_parameters(self):
        """Test BPM detection with invalid parameters."""
        audio = np.random.randn(22050)
        
        # Invalid tempo prior
        with pytest.raises(BPMDetectionError):
            await self.detector.detect_bpm(
                audio=audio,
                sample_rate=22050,
                tempo_prior=10.0  # Too low
            )
        
        # Invalid max tempo
        with pytest.raises(BPMDetectionError):
            await self.detector.detect_bpm(
                audio=audio,
                sample_rate=22050,
                max_tempo=50.0  # Too low
            )
    
    @pytest.mark.asyncio
    async def test_detect_bpm_error_handling(self):
        """Test error handling in BPM detection."""
        # Invalid audio
        with pytest.raises(AudioValidationError):
            await self.detector.detect_bpm(
                audio=np.array([np.nan]),
                sample_rate=22050
            )
    
    @pytest.mark.asyncio
    async def test_get_metrics(self):
        """Test metrics retrieval."""
        # Perform some detections
        audio = np.random.randn(22050)
        
        for _ in range(3):
            await self.detector.detect_bpm(audio, sample_rate=22050)
        
        metrics = await self.detector.get_metrics()
        
        assert metrics['total_operations'] == 3
        assert 'detect_bpm' in metrics['operation_stats']
    
    @pytest.mark.asyncio
    async def test_cleanup(self):
        """Test detector cleanup."""
        # Should not raise any exceptions
        await self.detector.cleanup()


class TestErrorHandling:
    """Test error handling in audio analyzers."""
    
    @pytest.mark.asyncio
    async def test_quantum_audio_validator(self):
        """Test quantum audio validator decorator."""
        from async_audio_analyzers import quantum_audio_validator
        
        @quantum_audio_validator()
        async def test_function(audio):
            return SpectralFeatures(
                frequencies=np.linspace(0, 11025, 1025),
                magnitudes=np.random.randn(1025),
                sample_rate=22050
            )
        
        # Valid input
        audio = np.random.randn(22050)
        result = await test_function(audio)
        assert isinstance(result, SpectralFeatures)
        
        # Invalid input (non-finite)
        with pytest.raises(AudioAnalysisError):
            await test_function(np.array([1.0, np.nan, 3.0]))
    
    @pytest.mark.asyncio
    async def test_error_propagation(self):
        """Test error propagation through the pipeline."""
        analyzer = QuantumSpectralAnalyzer()
        
        # Create input that would cause processing errors
        audio = np.random.randn(22050)
        
        # Mock processing to raise an error
        with patch.object(analyzer, '_analyze_spectrum_sync', 
                         side_effect=Exception("Processing error")):
            with pytest.raises(SpectralAnalysisError):
                await analyzer.analyze_spectrum(audio, sample_rate=22050)
    
    @pytest.mark.asyncio
    async def test_error_context_preservation(self):
        """Test that error context is preserved."""
        analyzer = QuantumSpectralAnalyzer()
        
        # Create input that would cause validation error
        with pytest.raises(AudioValidationError) as exc_info:
            await analyzer.analyze_spectrum(np.array([np.nan]), sample_rate=22050)
        
        error = exc_info.value
        assert error.error_code == "NON_FINITE_AUDIO"
        assert "non-finite values" in str(error).lower()


class TestIntegration:
    """Integration tests for audio analyzers."""
    
    @pytest.mark.asyncio
    async def test_full_analysis_workflow(self):
        """Test complete audio analysis workflow."""
        analyzer = QuantumSpectralAnalyzer(
            cache_size=100,
            max_workers=2,
            enable_caching=True
        )
        
        detector = QuantumBPMDetector(
            cache_size=100,
            max_workers=2,
            enable_caching=True
        )
        
        # Generate test audio
        sample_rate = 22050
        duration = 3.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio = 0.5 * np.sin(2 * np.pi * 440 * t) + 0.2 * np.random.randn(len(t))
        
        # Perform spectral analysis
        spectral_features = await analyzer.analyze_spectrum(
            audio=audio,
            sample_rate=sample_rate,
            extract_features=True
        )
        
        # Perform BPM detection
        bpm_result = await detector.detect_bpm(
            audio=audio,
            sample_rate=sample_rate,
            method='librosa'
        )
        
        # Validate results
        assert spectral_features is not None
        assert bpm_result is not None
        assert spectral_features.sample_rate == sample_rate
        assert bpm_result.sample_rate == sample_rate
        
        # Check that features were extracted
        assert spectral_features.spectral_centroid is not None
        assert spectral_features.spectral_bandwidth is not None
        assert spectral_features.zero_crossing_rate is not None
        
        # Check BPM is reasonable
        assert 20.0 <= bpm_result.bpm <= 300.0
        assert 0.0 <= bpm_result.confidence <= 1.0
        
        await analyzer.cleanup()
        await detector.cleanup()
    
    @pytest.mark.asyncio
    async def test_concurrent_analysis(self):
        """Test concurrent audio analysis."""
        analyzer = QuantumSpectralAnalyzer(max_workers=4)
        detector = QuantumBPMDetector(max_workers=4)
        
        # Create multiple audio samples
        audio_samples = []
        for i in range(10):
            sample_rate = 22050
            duration = 3.0
            t = np.linspace(0, duration, int(sample_rate * duration))
            audio = np.sin(2 * np.pi * (440 + i * 50) * t) + 0.1 * np.random.randn(len(t))
            audio_samples.append(audio)
        
        # Process concurrently
        spectral_tasks = [
            analyzer.analyze_spectrum(audio, sample_rate=22050)
            for audio in audio_samples
        ]
        
        bpm_tasks = [
            detector.detect_bpm(audio, sample_rate=22050)
            for audio in audio_samples
        ]
        
        # Run all tasks
        spectral_results = await asyncio.gather(*spectral_tasks)
        bpm_results = await asyncio.gather(*bpm_tasks)
        
        # Validate all results
        for spectral_result in spectral_results:
            assert spectral_result is not None
            assert isinstance(spectral_result, SpectralFeatures)
        
        for bpm_result in bpm_results:
            assert bpm_result is not None
            assert isinstance(bpm_result, BPMResult)
            assert 20.0 <= bpm_result.bpm <= 300.0
        
        await analyzer.cleanup()
        await detector.cleanup()


if __name__ == "__main__":
    pytest.main([__file__, "-v"]) 