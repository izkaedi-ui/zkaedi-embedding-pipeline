"""
Quantum-Precision Audio Processing Testing Suite
==============================================

Comprehensive testing framework with unit tests, integration tests,
performance benchmarks, and quantum precision validation.

Author: Audio AI Engineering Team
Version: 2.0.0
"""

import asyncio
import gc
import json
import logging
import shutil
import statistics
import tempfile
import time
import tracemalloc
import warnings
from collections import defaultdict
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from functools import wraps
from pathlib import Path
from typing import (Any, AsyncGenerator, Callable, Dict, Generator, List,
                    Optional, Protocol, Tuple, Union)
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import numpy.testing as npt
import psutil
import pytest
import pytest_asyncio
import soundfile as sf

# Test configuration and constants
TEST_SAMPLE_RATE = 22050
TEST_DURATION = 5.0  # seconds
EPSILON_TOLERANCE = 1e-12
PERFORMANCE_TOLERANCE_MS = 1000  # 1 second max for most operations
MEMORY_TOLERANCE_MB = 100  # 100MB max memory increase
PRECISION_TOLERANCE = 1e-10


# Test data generators
class AudioTestDataGenerator:
    """Generate various types of test audio data."""
    
    @staticmethod
    def generate_sine_wave(
        frequency: float = 440.0,
        duration: float = TEST_DURATION,
        sample_rate: int = TEST_SAMPLE_RATE,
        amplitude: float = 0.5
    ) -> Tuple[np.ndarray, int]:
        """Generate sine wave test audio."""
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        audio = amplitude * np.sin(2 * np.pi * frequency * t)
        return audio.astype(np.float64), sample_rate
    
    @staticmethod
    def generate_white_noise(
        duration: float = TEST_DURATION,
        sample_rate: int = TEST_SAMPLE_RATE,
        amplitude: float = 0.1
    ) -> Tuple[np.ndarray, int]:
        """Generate white noise test audio."""
        n_samples = int(sample_rate * duration)
        audio = amplitude * np.random.randn(n_samples)
        return audio.astype(np.float64), sample_rate
    
    @staticmethod
    def generate_chirp(
        f0: float = 100.0,
        f1: float = 1000.0,
        duration: float = TEST_DURATION,
        sample_rate: int = TEST_SAMPLE_RATE,
        amplitude: float = 0.5
    ) -> Tuple[np.ndarray, int]:
        """Generate chirp (frequency sweep) test audio."""
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        frequency = f0 + (f1 - f0) * t / duration
        phase = 2 * np.pi * np.cumsum(frequency) / sample_rate
        audio = amplitude * np.sin(phase)
        return audio.astype(np.float64), sample_rate
    
    @staticmethod
    def generate_complex_audio(
        duration: float = TEST_DURATION,
        sample_rate: int = TEST_SAMPLE_RATE
    ) -> Tuple[np.ndarray, int]:
        """Generate complex multi-component test audio."""
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        
        # Multiple sine waves
        audio = (0.3 * np.sin(2 * np.pi * 220 * t) +  # A3
                0.2 * np.sin(2 * np.pi * 440 * t) +   # A4
                0.1 * np.sin(2 * np.pi * 880 * t) +   # A5
                0.05 * np.random.randn(len(t)))       # Noise
        
        # Add envelope
        envelope = np.exp(-t / (duration / 3))
        audio = audio * envelope
        
        return audio.astype(np.float64), sample_rate
    
    @staticmethod
    def generate_silence(
        duration: float = TEST_DURATION,
        sample_rate: int = TEST_SAMPLE_RATE
    ) -> Tuple[np.ndarray, int]:
        """Generate silence test audio."""
        n_samples = int(sample_rate * duration)
        audio = np.zeros(n_samples, dtype=np.float64)
        return audio, sample_rate
    
    @staticmethod
    def generate_impulse(
        duration: float = TEST_DURATION,
        sample_rate: int = TEST_SAMPLE_RATE,
        impulse_position: float = 1.0
    ) -> Tuple[np.ndarray, int]:
        """Generate impulse test audio."""
        n_samples = int(sample_rate * duration)
        audio = np.zeros(n_samples, dtype=np.float64)
        impulse_idx = int(impulse_position * sample_rate)
        if 0 <= impulse_idx < n_samples:
            audio[impulse_idx] = 1.0
        return audio, sample_rate


class AudioFileTestHelper:
    """Helper for creating temporary audio files for testing."""
    
    def __init__(self, temp_dir: Optional[Path] = None):
        self.temp_dir = temp_dir or Path(tempfile.mkdtemp())
        self.temp_files: List[Path] = []
    
    def create_audio_file(
        self,
        audio_data: np.ndarray,
        sample_rate: int,
        filename: str = "test_audio.wav",
        format: str = "WAV"
    ) -> Path:
        """Create temporary audio file."""
        file_path = self.temp_dir / filename
        sf.write(str(file_path), audio_data, sample_rate, format=format)
        self.temp_files.append(file_path)
        return file_path
    
    def cleanup(self):
        """Clean up temporary files."""
        for file_path in self.temp_files:
            if file_path.exists():
                file_path.unlink()
        
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)


@dataclass
class TestMetrics:
    """Test execution metrics."""
    
    test_name: str
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    duration_ms: Optional[float] = None
    memory_before_mb: Optional[float] = None
    memory_after_mb: Optional[float] = None
    memory_peak_mb: Optional[float] = None
    success: bool = True
    error_message: Optional[str] = None
    
    def finalize(self) -> None:
        """Finalize metrics calculation."""
        if self.end_time is None:
            self.end_time = time.time()
        
        self.duration_ms = (self.end_time - self.start_time) * 1000.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'test_name': self.test_name,
            'duration_ms': self.duration_ms,
            'memory_before_mb': self.memory_before_mb,
            'memory_after_mb': self.memory_after_mb,
            'memory_peak_mb': self.memory_peak_mb,
            'success': self.success,
            'error_message': self.error_message
        }


class QuantumTestProfiler:
    """Performance profiler for quantum precision tests."""
    
    def __init__(self):
        self.metrics_history: List[TestMetrics] = []
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    @asynccontextmanager
    async def profile_test(self, test_name: str) -> AsyncGenerator[TestMetrics, None]:
        """Profile test execution with memory tracking."""
        metrics = TestMetrics(test_name=test_name)
        
        # Start memory tracing
        tracemalloc.start()
        
        # Capture initial memory
        try:
            process = psutil.Process()
            metrics.memory_before_mb = process.memory_info().rss / (1024 * 1024)
        except Exception:
            pass
        
        try:
            yield metrics
        except Exception as e:
            metrics.success = False
            metrics.error_message = str(e)
            raise
        finally:
            # Capture final memory
            try:
                process = psutil.Process()
                metrics.memory_after_mb = process.memory_info().rss / (1024 * 1024)
                
                # Get peak memory
                current, peak = tracemalloc.get_traced_memory()
                metrics.memory_peak_mb = peak / (1024 * 1024)
                
            except Exception:
                pass
            
            tracemalloc.stop()
            metrics.finalize()
            self.metrics_history.append(metrics)
            
            # Log performance warnings
            if metrics.duration_ms and metrics.duration_ms > PERFORMANCE_TOLERANCE_MS:
                self.logger.warning(
                    f"Slow test detected: {test_name} took {metrics.duration_ms:.2f}ms"
                )
            
            if (metrics.memory_before_mb and metrics.memory_after_mb and 
                metrics.memory_after_mb - metrics.memory_before_mb > MEMORY_TOLERANCE_MB):
                self.logger.warning(
                    f"High memory usage in test: {test_name} "
                    f"increased by {metrics.memory_after_mb - metrics.memory_before_mb:.2f}MB"
                )
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report."""
        if not self.metrics_history:
            return {"message": "No test metrics available"}
        
        successful_tests = [m for m in self.metrics_history if m.success]
        failed_tests = [m for m in self.metrics_history if not m.success]
        
        durations = [m.duration_ms for m in successful_tests if m.duration_ms]
        memory_usage = [
            m.memory_after_mb - m.memory_before_mb 
            for m in successful_tests 
            if m.memory_before_mb and m.memory_after_mb
        ]
        
        return {
            'summary': {
                'total_tests': len(self.metrics_history),
                'successful_tests': len(successful_tests),
                'failed_tests': len(failed_tests),
                'success_rate': len(successful_tests) / len(self.metrics_history) if self.metrics_history else 0
            },
            'performance': {
                'duration_stats_ms': {
                    'mean': statistics.mean(durations) if durations else 0,
                    'median': statistics.median(durations) if durations else 0,
                    'std': statistics.stdev(durations) if len(durations) > 1 else 0,
                    'min': min(durations) if durations else 0,
                    'max': max(durations) if durations else 0,
                    'p95': np.percentile(durations, 95) if durations else 0
                },
                'memory_stats_mb': {
                    'mean': statistics.mean(memory_usage) if memory_usage else 0,
                    'median': statistics.median(memory_usage) if memory_usage else 0,
                    'max': max(memory_usage) if memory_usage else 0,
                    'total_leaked': sum(m for m in memory_usage if m > 0) if memory_usage else 0
                }
            },
            'failed_tests': [
                {'name': m.test_name, 'error': m.error_message}
                for m in failed_tests
            ],
            'slow_tests': [
                {'name': m.test_name, 'duration_ms': m.duration_ms}
                for m in successful_tests
                if m.duration_ms and m.duration_ms > PERFORMANCE_TOLERANCE_MS
            ]
        }


# Quantum precision test decorators
def quantum_precision_test(tolerance: float = PRECISION_TOLERANCE):
    """Decorator for quantum precision validation in tests."""
    
    def decorator(test_func):
        @wraps(test_func)
        async def wrapper(*args, **kwargs):
            # Run test
            result = await test_func(*args, **kwargs)
            
            # Validate numerical precision if result contains arrays
            if isinstance(result, np.ndarray):
                assert np.all(np.isfinite(result)), "Test result contains non-finite values"
                
                # Check for proper precision
                if result.dtype.kind == 'f':  # floating point
                    precision_error = np.fabs(result - np.round(result, decimals=int(-np.log10(tolerance))))
                    max_error = np.max(precision_error)
                    assert max_error <= tolerance, f"Precision error {max_error} exceeds tolerance {tolerance}"
            
            return result
        
        return wrapper
    return decorator


def performance_test(max_duration_ms: float = PERFORMANCE_TOLERANCE_MS, max_memory_mb: float = MEMORY_TOLERANCE_MB):
    """Decorator for performance validation in tests."""
    
    def decorator(test_func):
        @wraps(test_func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            
            # Capture initial memory
            process = psutil.Process()
            memory_before = process.memory_info().rss / (1024 * 1024)
            
            # Run test
            result = await test_func(*args, **kwargs)
            
            # Check performance
            duration_ms = (time.time() - start_time) * 1000
            memory_after = process.memory_info().rss / (1024 * 1024)
            memory_increase = memory_after - memory_before
            
            assert duration_ms <= max_duration_ms, \
                f"Test took {duration_ms:.2f}ms, exceeding limit of {max_duration_ms}ms"
            
            assert memory_increase <= max_memory_mb, \
                f"Test used {memory_increase:.2f}MB, exceeding limit of {max_memory_mb}MB"
            
            return result
        
        return wrapper
    return decorator


# Test fixtures
@pytest_asyncio.fixture
async def audio_test_data():
    """Fixture providing various audio test data."""
    generator = AudioTestDataGenerator()
    
    return {
        'sine_wave': generator.generate_sine_wave(),
        'white_noise': generator.generate_white_noise(),
        'chirp': generator.generate_chirp(),
        'complex_audio': generator.generate_complex_audio(),
        'silence': generator.generate_silence(),
        'impulse': generator.generate_impulse()
    }


@pytest_asyncio.fixture
async def audio_file_helper():
    """Fixture providing audio file test helper."""
    helper = AudioFileTestHelper()
    yield helper
    helper.cleanup()


@pytest_asyncio.fixture
async def test_profiler():
    """Fixture providing test profiler."""
    return QuantumTestProfiler()


@pytest_asyncio.fixture
async def quantum_service():
    """Fixture providing initialized quantum audio service."""
    # Import here to avoid circular imports
    from .quantum_audio_service import (QuantumAudioProcessingService,
                                        ServiceConfig)
    
    config = ServiceConfig(debug=True)
    service = QuantumAudioProcessingService(config=config)
    
    await service.initialize()
    yield service
    await service.shutdown()


# Unit Tests for Core Components
class TestAudioTestDataGenerator:
    """Test the audio test data generator."""
    
    @quantum_precision_test()
    async def test_generate_sine_wave(self):
        """Test sine wave generation."""
        audio, sr = AudioTestDataGenerator.generate_sine_wave(frequency=440.0)
        
        # Validate output
        assert isinstance(audio, np.ndarray)
        assert audio.dtype == np.float64
        assert sr == TEST_SAMPLE_RATE
        assert len(audio) == int(TEST_SAMPLE_RATE * TEST_DURATION)
        
        # Validate frequency content (basic check)
        fft = np.fft.fft(audio)
        freqs = np.fft.fftfreq(len(audio), 1/sr)
        
        # Find peak frequency
        peak_idx = np.argmax(np.abs(fft[:len(fft)//2]))
        peak_freq = freqs[peak_idx]
        
        assert abs(peak_freq - 440.0) < 5.0, f"Peak frequency {peak_freq} not near 440Hz"
        
        return audio
    
    @quantum_precision_test()
    async def test_generate_white_noise(self):
        """Test white noise generation."""
        audio, sr = AudioTestDataGenerator.generate_white_noise()
        
        # Validate output
        assert isinstance(audio, np.ndarray)
        assert audio.dtype == np.float64
        assert sr == TEST_SAMPLE_RATE
        
        # Check noise properties
        assert np.std(audio) > 0.05, "Noise standard deviation too low"
        assert abs(np.mean(audio)) < 0.1, "Noise mean not near zero"
        
        return audio
    
    @performance_test(max_duration_ms=100)
    async def test_generation_performance(self):
        """Test audio generation performance."""
        generator = AudioTestDataGenerator()
        
        # Generate multiple types rapidly
        sine_wave = generator.generate_sine_wave()
        noise = generator.generate_white_noise()
        chirp = generator.generate_chirp()
        
        assert all(isinstance(audio, np.ndarray) for audio, _ in [sine_wave, noise, chirp])
        return True


class TestQuantumEmbeddingExtractor:
    """Test the quantum embedding extractor."""
    
    @pytest_asyncio.fixture
    async def mock_extractor(self):
        """Create mock embedding extractor for testing."""
        from .embedding_pipeline import QuantumEmbeddingExtractor
        
        extractor = QuantumEmbeddingExtractor(
            cache_size=10,
            max_workers=1,
            enable_caching=True
        )
        
        # Mock the models since we don't have real fitted models
        extractor.scaler = MagicMock()
        extractor.scaler.transform = MagicMock(return_value=np.random.randn(1, 128))
        extractor.pca = MagicMock()
        extractor.pca.transform = MagicMock(return_value=np.random.randn(1, 64))
        extractor._is_initialized = True
        
        yield extractor
        await extractor.cleanup()
    
    @quantum_precision_test()
    async def test_extract_embeddings(self, mock_extractor):
        """Test embedding extraction with quantum precision."""
        # Create test features
        test_features = np.random.randn(1, 128).astype(np.float64)
        
        # Extract embeddings
        embeddings, metrics = await mock_extractor.extract_embeddings(
            test_features,
            normalize=True
        )
        
        # Validate output
        assert isinstance(embeddings, np.ndarray)
        assert embeddings.dtype == np.float64
        assert np.all(np.isfinite(embeddings))
        
        # Check normalization
        norm = np.linalg.norm(embeddings)
        assert abs(norm - 1.0) < PRECISION_TOLERANCE, f"Embedding norm {norm} not close to 1.0"
        
        # Validate metrics
        assert metrics.duration_ms is not None
        assert metrics.duration_ms >= 0
        
        return embeddings
    
    @quantum_precision_test()
    async def test_input_validation(self, mock_extractor):
        """Test input validation with quantum precision."""
        # Test invalid inputs
        with pytest.raises(Exception):
            await mock_extractor.extract_embeddings(None)
        
        with pytest.raises(Exception):
            await mock_extractor.extract_embeddings(np.array([np.inf, np.nan]))
        
        with pytest.raises(Exception):
            await mock_extractor.extract_embeddings(np.random.randn(10000))  # Too large
        
        return True
    
    @performance_test(max_duration_ms=500)
    async def test_caching_performance(self, mock_extractor):
        """Test caching performance."""
        test_features = np.random.randn(1, 128).astype(np.float64)
        
        # First extraction (cache miss)
        start_time = time.time()
        embeddings1, metrics1 = await mock_extractor.extract_embeddings(test_features)
        first_duration = time.time() - start_time
        
        # Second extraction (cache hit)
        start_time = time.time()
        embeddings2, metrics2 = await mock_extractor.extract_embeddings(test_features)
        second_duration = time.time() - start_time
        
        # Validate caching worked
        assert metrics2.cache_hit, "Second extraction should be cache hit"
        assert second_duration < first_duration, "Cached extraction should be faster"
        
        # Results should be identical
        npt.assert_array_equal(embeddings1, embeddings2)
        
        return True


class TestQuantumSpectralAnalyzer:
    """Test the quantum spectral analyzer."""
    
    @pytest_asyncio.fixture
    async def spectral_analyzer(self):
        """Create spectral analyzer for testing."""
        from .async_audio_analyzers import QuantumSpectralAnalyzer
        
        analyzer = QuantumSpectralAnalyzer(
            cache_size=10,
            max_workers=1,
            enable_caching=True
        )
        
        yield analyzer
    
    @quantum_precision_test()
    async def test_analyze_spectrum_sine_wave(self, spectral_analyzer, audio_test_data):
        """Test spectral analysis of sine wave."""
        audio, sample_rate = audio_test_data['sine_wave']
        
        # Analyze spectrum
        features = await spectral_analyzer.analyze_spectrum(
            audio=audio,
            sample_rate=sample_rate,
            extract_features=True
        )
        
        # Validate output
        assert features.frequencies is not None
        assert features.magnitudes is not None
        assert np.all(np.isfinite(features.frequencies))
        assert np.all(np.isfinite(features.magnitudes))
        
        # Check spectral features
        assert features.spectral_centroid is not None
        assert features.spectral_centroid > 0
        assert np.isfinite(features.spectral_centroid)
        
        assert features.spectral_bandwidth is not None
        assert features.spectral_bandwidth > 0
        assert np.isfinite(features.spectral_bandwidth)
        
        # MFCC should be extracted
        assert features.mfcc is not None
        assert len(features.mfcc) == 13  # Default number of coefficients
        assert np.all(np.isfinite(features.mfcc))
        
        return features
    
    @quantum_precision_test()
    async def test_analyze_spectrum_noise(self, spectral_analyzer, audio_test_data):
        """Test spectral analysis of white noise."""
        audio, sample_rate = audio_test_data['white_noise']
        
        features = await spectral_analyzer.analyze_spectrum(
            audio=audio,
            sample_rate=sample_rate,
            extract_features=True
        )
        
        # Noise should have relatively flat spectrum
        magnitude_std = np.std(features.magnitudes)
        magnitude_mean = np.mean(features.magnitudes)
        
        # Coefficient of variation should be reasonable for white noise
        cv = magnitude_std / magnitude_mean if magnitude_mean > 0 else float('inf')
        assert cv < 2.0, f"Noise spectrum coefficient of variation {cv} too high"
        
        return features
    
    @performance_test(max_duration_ms=1000)
    async def test_spectral_analysis_performance(self, spectral_analyzer, audio_test_data):
        """Test spectral analysis performance."""
        audio, sample_rate = audio_test_data['complex_audio']
        
        # Multiple analyses to test consistency
        durations = []
        
        for _ in range(5):
            start_time = time.time()
            features = await spectral_analyzer.analyze_spectrum(audio, sample_rate)
            duration = time.time() - start_time
            durations.append(duration)
            
            assert features is not None
        
        # Check consistency
        avg_duration = statistics.mean(durations)
        std_duration = statistics.stdev(durations) if len(durations) > 1 else 0
        
        assert std_duration / avg_duration < 0.5, "Performance too inconsistent"
        
        return True


class TestQuantumBPMDetector:
    """Test the quantum BPM detector."""
    
    @pytest_asyncio.fixture
    async def bpm_detector(self):
        """Create BPM detector for testing."""
        from .async_audio_analyzers import QuantumBPMDetector
        
        detector = QuantumBPMDetector(
            cache_size=10,
            max_workers=1,
            enable_caching=True
        )
        
        yield detector
        await detector.cleanup()
    
    @quantum_precision_test()
    async def test_detect_bpm_complex_audio(self, bpm_detector, audio_test_data):
        """Test BPM detection on complex audio."""
        audio, sample_rate = audio_test_data['complex_audio']
        
        # Detect BPM
        result = await bpm_detector.detect_bpm(
            audio=audio,
            sample_rate=sample_rate,
            method='librosa'
        )
        
        # Validate output
        assert result.bpm is not None
        assert 20.0 <= result.bpm <= 300.0, f"BPM {result.bpm} outside valid range"
        assert np.isfinite(result.bpm)
        
        assert 0.0 <= result.confidence <= 1.0, f"Confidence {result.confidence} outside [0,1]"
        assert np.isfinite(result.confidence)
        
        # Check optional fields
        if result.onset_times is not None:
            assert np.all(np.isfinite(result.onset_times))
            assert np.all(result.onset_times >= 0)
        
        return result
    
    @quantum_precision_test()
    async def test_bpm_detection_silence(self, bpm_detector, audio_test_data):
        """Test BPM detection on silence."""
        audio, sample_rate = audio_test_data['silence']
        
        # BPM detection on silence should still work (low confidence)
        result = await bpm_detector.detect_bpm(
            audio=audio,
            sample_rate=sample_rate
        )
        
        # Should have low confidence for silence
        assert result.confidence < 0.5, f"Confidence {result.confidence} too high for silence"
        
        return result
    
    @performance_test(max_duration_ms=2000)
    async def test_bpm_detection_performance(self, bpm_detector, audio_test_data):
        """Test BPM detection performance."""
        audio, sample_rate = audio_test_data['chirp']
        
        start_time = time.time()
        result = await bpm_detector.detect_bpm(audio, sample_rate)
        duration = time.time() - start_time
        
        assert result is not None
        assert duration < 2.0, f"BPM detection took {duration:.2f}s, too slow"
        
        return True


# Integration Tests
class TestQuantumAudioProcessingService:
    """Test the complete quantum audio processing service."""
    
    @quantum_precision_test()
    async def test_service_initialization(self, quantum_service):
        """Test service initialization."""
        assert quantum_service._initialized
        assert not quantum_service._shutdown
        
        # Check registered backends
        assert len(quantum_service.audio_loaders) > 0
        assert len(quantum_service.spectral_analyzers) > 0
        assert len(quantum_service.bpm_detectors) > 0
        assert len(quantum_service.embedding_extractors) > 0
        
        return True
    
    @quantum_precision_test()
    async def test_load_audio_file(self, quantum_service, audio_file_helper, audio_test_data):
        """Test audio file loading."""
        # Create test audio file
        audio_data, sample_rate = audio_test_data['sine_wave']
        file_path = audio_file_helper.create_audio_file(audio_data, sample_rate)
        
        # Load audio
        loaded_audio, loaded_sr = await quantum_service.load_audio(file_path)
        
        # Validate loaded audio
        assert isinstance(loaded_audio, np.ndarray)
        assert loaded_audio.dtype == np.float64
        assert np.all(np.isfinite(loaded_audio))
        assert loaded_sr == quantum_service.config.audio.sample_rate
        
        # Audio should be similar (allowing for resampling differences)
        correlation = np.corrcoef(audio_data[:len(loaded_audio)], loaded_audio)[0, 1]
        assert correlation > 0.9, f"Loaded audio correlation {correlation} too low"
        
        return loaded_audio
    
    @quantum_precision_test()
    async def test_complete_audio_processing(self, quantum_service, audio_file_helper, audio_test_data):
        """Test complete audio file processing pipeline."""
        # Create test audio file
        audio_data, sample_rate = audio_test_data['complex_audio']
        file_path = audio_file_helper.create_audio_file(audio_data, sample_rate)
        
        # Process audio file completely
        results = await quantum_service.process_audio_file(
            file_path,
            include_spectral=True,
            include_bpm=True,
            include_embeddings=True
        )
        
        # Validate results
        assert results['success']
        assert len(results['errors']) == 0
        
        # Check audio info
        audio_info = results['audio_info']
        assert audio_info['sample_rate'] == quantum_service.config.audio.sample_rate
        assert audio_info['duration_seconds'] > 0
        
        # Check spectral features
        spectral_features = results['spectral_features']
        assert spectral_features is not None
        assert spectral_features['spectral_centroid'] is not None
        assert spectral_features['frequencies'] is not None
        
        # Check BPM result
        bpm_result = results['bpm_result']
        assert bmp_result is not None
        assert 20.0 <= bpm_result['bpm'] <= 300.0
        
        # Check embeddings
        embeddings = results['embeddings']
        assert embeddings is not None
        assert embeddings['dimension'] > 0
        assert len(embeddings['vector']) == embeddings['dimension']
        
        return results
    
    @performance_test(max_duration_ms=5000)
    async def test_service_performance(self, quantum_service, audio_file_helper, audio_test_data):
        """Test service performance under load."""
        # Create multiple test files
        test_files = []
        for i, (name, (audio_data, sample_rate)) in enumerate(audio_test_data.items()):
            file_path = audio_file_helper.create_audio_file(
                audio_data, sample_rate, f"test_{name}_{i}.wav"
            )
            test_files.append(file_path)
        
        # Process all files
        results = []
        start_time = time.time()
        
        for file_path in test_files:
            result = await quantum_service.process_audio_file(file_path)
            results.append(result)
        
        total_duration = time.time() - start_time
        
        # Validate results
        assert all(r['success'] for r in results), "Some processing failed"
        assert total_duration < 5.0, f"Batch processing took {total_duration:.2f}s, too slow"
        
        # Check average processing time
        avg_time = statistics.mean(r['processing_time_ms'] for r in results)
        assert avg_time < 1000, f"Average processing time {avg_time:.2f}ms too slow"
        
        return results
    
    @quantum_precision_test()
    async def test_service_health_check(self, quantum_service):
        """Test service health check."""
        health = await quantum_service.get_health_check()
        
        assert health['status'] in ['healthy', 'degraded', 'unhealthy']
        assert 'checks' in health
        assert 'timestamp' in health
        
        # Initialization check should pass
        assert health['checks']['initialization']['status'] == 'pass'
        
        return health
    
    @quantum_precision_test()
    async def test_service_status(self, quantum_service):
        """Test service status reporting."""
        status = await quantum_service.get_service_status()
        
        # Validate status structure
        assert 'service_info' in status
        assert 'processing_statistics' in status
        assert 'registered_backends' in status
        assert 'configuration' in status
        
        # Check service info
        service_info = status['service_info']
        assert service_info['initialized']
        assert not service_info['shutdown']
        assert service_info['uptime_seconds'] > 0
        
        return status


# Benchmark Tests
class TestPerformanceBenchmarks:
    """Performance benchmark tests."""
    
    @performance_test(max_duration_ms=500)
    async def test_embedding_extraction_benchmark(self, test_profiler):
        """Benchmark embedding extraction performance."""
        from .embedding_pipeline import QuantumEmbeddingExtractor

        # Create mock extractor
        extractor = QuantumEmbeddingExtractor(cache_size=100, enable_caching=True)
        extractor.scaler = MagicMock()
        extractor.scaler.transform = MagicMock(return_value=np.random.randn(1, 128))
        extractor.pca = MagicMock()
        extractor.pca.transform = MagicMock(return_value=np.random.randn(1, 64))
        extractor._is_initialized = True
        
        # Benchmark multiple extractions
        test_features = [np.random.randn(1, 128) for _ in range(10)]
        durations = []
        
        async with test_profiler.profile_test("embedding_extraction_benchmark"):
            for features in test_features:
                start_time = time.time()
                embeddings, metrics = await extractor.extract_embeddings(features)
                duration = time.time() - start_time
                durations.append(duration * 1000)  # Convert to ms
                
                assert embeddings is not None
        
        # Analyze performance
        avg_duration = statistics.mean(durations)
        max_duration = max(durations)
        
        assert avg_duration < 50, f"Average extraction time {avg_duration:.2f}ms too slow"
        assert max_duration < 100, f"Max extraction time {max_duration:.2f}ms too slow"
        
        await extractor.cleanup()
        return durations
    
    @performance_test(max_duration_ms=2000)
    async def test_spectral_analysis_benchmark(self, test_profiler, audio_test_data):
        """Benchmark spectral analysis performance."""
        from .async_audio_analyzers import QuantumSpectralAnalyzer
        
        analyzer = QuantumSpectralAnalyzer(cache_size=50, enable_caching=True)
        
        # Test different audio types
        test_cases = [
            ('sine_wave', audio_test_data['sine_wave']),
            ('white_noise', audio_test_data['white_noise']),
            ('complex_audio', audio_test_data['complex_audio'])
        ]
        
        results = {}
        
        async with test_profiler.profile_test("spectral_analysis_benchmark"):
            for name, (audio, sample_rate) in test_cases:
                durations = []
                
                for _ in range(3):
                    start_time = time.time()
                    features = await analyzer.analyze_spectrum(
                        audio, sample_rate, extract_features=True
                    )
                    duration = time.time() - start_time
                    durations.append(duration * 1000)
                    
                    assert features is not None
                
                results[name] = {
                    'avg_duration_ms': statistics.mean(durations),
                    'max_duration_ms': max(durations)
                }
        
        # Validate performance
        for name, perf in results.items():
            assert perf['avg_duration_ms'] < 500, \
                f"{name} average analysis time {perf['avg_duration_ms']:.2f}ms too slow"
        
        return results
    
    @performance_test(max_duration_ms=10000)
    async def test_full_pipeline_benchmark(self, test_profiler, audio_file_helper):
        """Benchmark full processing pipeline."""
        from .quantum_audio_service import (QuantumAudioProcessingService,
                                            ServiceConfig)

        # Create service with performance config
        config = ServiceConfig(
            performance={'max_workers': 1, 'enable_profiling': True}
        )
        service = QuantumAudioProcessingService(config=config)
        await service.initialize()
        
        try:
            # Create test audio files of different sizes
            durations = [1.0, 2.0, 5.0]  # seconds
            test_files = []
            
            for duration in durations:
                audio_data, sample_rate = AudioTestDataGenerator.generate_complex_audio(
                    duration=duration
                )
                file_path = audio_file_helper.create_audio_file(
                    audio_data, sample_rate, f"benchmark_{duration}s.wav"
                )
                test_files.append((duration, file_path))
            
            # Benchmark processing
            results = {}
            
            async with test_profiler.profile_test("full_pipeline_benchmark"):
                for duration, file_path in test_files:
                    start_time = time.time()
                    result = await service.process_audio_file(file_path)
                    processing_time = time.time() - start_time
                    
                    assert result['success']
                    
                    results[f"{duration}s"] = {
                        'processing_time_ms': processing_time * 1000,
                        'reported_time_ms': result['processing_time_ms']
                    }
            
            # Validate scaling
            for duration_key, perf in results.items():
                duration = float(duration_key.rstrip('s'))
                time_per_second = perf['processing_time_ms'] / duration
                
                assert time_per_second < 1000, \
                    f"Processing time per audio second {time_per_second:.2f}ms too slow"
            
            return results
            
        finally:
            await service.shutdown()


# Test runner and reporting
class QuantumTestRunner:
    """Comprehensive test runner with reporting."""
    
    def __init__(self):
        self.profiler = QuantumTestProfiler()
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all test suites and generate comprehensive report."""
        self.logger.info("Starting quantum precision test suite...")
        
        # Configure pytest
        pytest_args = [
            "-v",  # Verbose
            "--tb=short",  # Short traceback format
            "--asyncio-mode=auto",  # Auto async mode
            f"--junitxml=test_results.xml",  # JUnit XML output
            "--cov=.",  # Coverage
            "--cov-report=html",  # HTML coverage report
            "--cov-report=term-missing",  # Terminal coverage
        ]
        
        # Run tests
        start_time = time.time()
        
        try:
            # Run pytest programmatically
            exit_code = pytest.main(pytest_args + [__file__])
            
            test_duration = time.time() - start_time
            
            # Generate performance report
            perf_report = self.profiler.get_performance_report()
            
            # Create comprehensive report
            report = {
                'test_execution': {
                    'exit_code': exit_code,
                    'duration_seconds': test_duration,
                    'timestamp': time.time(),
                    'success': exit_code == 0
                },
                'performance': perf_report,
                'system_info': {
                    'platform': {
                        'system': __import__('platform').system(),
                        'python_version': __import__('sys').version.split()[0],
                        'cpu_count': psutil.cpu_count(),
                        'memory_total_gb': psutil.virtual_memory().total / (1024**3)
                    }
                }
            }
            
            # Save report
            report_path = Path("test_report.json")
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            self.logger.info(f"Test suite completed: {report_path}")
            
            return report
            
        except Exception as e:
            self.logger.error(f"Test execution failed: {str(e)}")
            raise


# Main test execution
if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Suppress warnings from libraries
    warnings.filterwarnings("ignore", category=UserWarning)
    warnings.filterwarnings("ignore", category=FutureWarning)
    
    # Run tests
    async def main():
        runner = QuantumTestRunner()
        
        try:
            report = await runner.run_all_tests()
            
            print("\n" + "="*80)
            print("QUANTUM PRECISION TEST SUITE REPORT")
            print("="*80)
            
            print(f"Test Execution: {'PASSED' if report['test_execution']['success'] else 'FAILED'}")
            print(f"Duration: {report['test_execution']['duration_seconds']:.2f} seconds")
            
            if 'performance' in report and 'summary' in report['performance']:
                perf = report['performance']['summary']
                print(f"Tests Run: {perf['total_tests']}")
                print(f"Success Rate: {perf['success_rate']:.1%}")
                
                if perf['failed_tests'] > 0:
                    print(f"Failed Tests: {perf['failed_tests']}")
                    
                    if 'failed_tests' in report['performance']:
                        for failed_test in report['performance']['failed_tests']:
                            print(f"  - {failed_test['name']}: {failed_test['error']}")
            
            print(f"\nDetailed report saved to: test_report.json")
            print("="*80)
            
        except Exception as e:
            print(f"Test runner failed: {str(e)}")
            raise
    
    asyncio.run(main())
