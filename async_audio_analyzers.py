"""
Quantum-Precision Async Audio Analysis System
===========================================

Production-ready spectral analysis and BPM detection with comprehensive error management,
type safety, and quantum-precision validation for real-time audio processing.

Author: Audio AI Engineering Team
Version: 2.0.0
"""

import asyncio
import hashlib
import logging
import pickle
import time
import warnings
from collections import defaultdict, deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from functools import lru_cache, wraps
from pathlib import Path
from typing import (Any, Awaitable, Callable, Dict, Generic, List, NamedTuple,
                    Optional, Protocol, Tuple, TypeVar, Union)

import aiofiles
import joblib
import librosa
import numpy as np
import numpy.typing as npt
import resampy
import scipy.signal
import scipy.stats
import soundfile as sf
from anyio import to_thread
from scipy.fft import fft, fftfreq

# Type definitions for quantum precision
FloatArray = npt.NDArray[np.floating]
ComplexArray = npt.NDArray[np.complexfloating]
AudioSignal = npt.NDArray[np.floating]
FrequencyArray = npt.NDArray[np.floating]
MagnitudeArray = npt.NDArray[np.floating]

T = TypeVar('T')
R = TypeVar('R')

# Quantum precision constants
EPSILON_TOLERANCE = 1e-12
FREQUENCY_TOLERANCE = 1e-6
BPM_TOLERANCE = 0.1
SPECTRAL_TOLERANCE = 1e-8
MIN_AUDIO_LENGTH = 0.1  # seconds
MAX_AUDIO_LENGTH = 600.0  # 10 minutes
MIN_SAMPLE_RATE = 8000
MAX_SAMPLE_RATE = 192000
DEFAULT_SAMPLE_RATE = 22050
CACHE_TTL_SECONDS = 1800


class AudioAnalysisError(Exception):
    """Base exception for audio analysis errors."""
    
    def __init__(self, message: str, error_code: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}
        self.timestamp = time.time()


class SpectralAnalysisError(AudioAnalysisError):
    """Specific error for spectral analysis failures."""
    pass


class BPMDetectionError(AudioAnalysisError):
    """Specific error for BPM detection failures."""
    pass


class AudioValidationError(AudioAnalysisError):
    """Error for audio input validation failures."""
    pass


@dataclass
class SpectralFeatures:
    """Comprehensive spectral analysis results with quantum precision validation."""
    
    frequencies: FrequencyArray
    magnitudes: MagnitudeArray
    phases: Optional[FloatArray] = None
    spectral_centroid: Optional[float] = None
    spectral_bandwidth: Optional[float] = None
    spectral_rolloff: Optional[float] = None
    zero_crossing_rate: Optional[float] = None
    mfcc: Optional[FloatArray] = None
    chroma: Optional[FloatArray] = None
    spectral_contrast: Optional[FloatArray] = None
    tonnetz: Optional[FloatArray] = None
    
    # Metadata
    sample_rate: int = DEFAULT_SAMPLE_RATE
    n_fft: int = 2048
    hop_length: int = 512
    computation_time_ms: Optional[float] = None
    
    def __post_init__(self):
        """Validate spectral features after initialization."""
        # Validate core arrays
        if not isinstance(self.frequencies, np.ndarray) or not isinstance(self.magnitudes, np.ndarray):
            raise SpectralAnalysisError(
                "Frequencies and magnitudes must be numpy arrays",
                "INVALID_SPECTRAL_ARRAYS"
            )
        
        if len(self.frequencies) != len(self.magnitudes):
            raise SpectralAnalysisError(
                f"Frequency and magnitude arrays length mismatch: "
                f"{len(self.frequencies)} vs {len(self.magnitudes)}",
                "ARRAY_LENGTH_MISMATCH",
                {"freq_len": len(self.frequencies), "mag_len": len(self.magnitudes)}
            )
        
        # Validate finite values
        if not np.all(np.isfinite(self.frequencies)) or not np.all(np.isfinite(self.magnitudes)):
            raise SpectralAnalysisError(
                "Spectral features contain non-finite values",
                "NON_FINITE_SPECTRAL_DATA"
            )
        
        # Validate frequency range
        if len(self.frequencies) > 0:
            if self.frequencies[0] < 0 or self.frequencies[-1] > self.sample_rate / 2:
                raise SpectralAnalysisError(
                    f"Invalid frequency range: [{self.frequencies[0]:.2f}, {self.frequencies[-1]:.2f}] Hz",
                    "INVALID_FREQUENCY_RANGE",
                    {
                        "min_freq": float(self.frequencies[0]),
                        "max_freq": float(self.frequencies[-1]),
                        "nyquist": self.sample_rate / 2
                    }
                )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "frequencies": self.frequencies.tolist() if self.frequencies is not None else None,
            "magnitudes": self.magnitudes.tolist() if self.magnitudes is not None else None,
            "phases": self.phases.tolist() if self.phases is not None else None,
            "spectral_centroid": self.spectral_centroid,
            "spectral_bandwidth": self.spectral_bandwidth,
            "spectral_rolloff": self.spectral_rolloff,
            "zero_crossing_rate": self.zero_crossing_rate,
            "mfcc": self.mfcc.tolist() if self.mfcc is not None else None,
            "chroma": self.chroma.tolist() if self.chroma is not None else None,
            "spectral_contrast": self.spectral_contrast.tolist() if self.spectral_contrast is not None else None,
            "tonnetz": self.tonnetz.tolist() if self.tonnetz is not None else None,
            "sample_rate": self.sample_rate,
            "n_fft": self.n_fft,
            "hop_length": self.hop_length,
            "computation_time_ms": self.computation_time_ms
        }


@dataclass
class BPMResult:
    """BPM detection result with confidence metrics and quantum precision validation."""
    
    bpm: float
    confidence: float
    tempo_track: Optional[FloatArray] = None
    beat_times: Optional[FloatArray] = None
    onset_times: Optional[FloatArray] = None
    
    # Analysis parameters
    method: str = "librosa"
    sample_rate: int = DEFAULT_SAMPLE_RATE
    computation_time_ms: Optional[float] = None
    
    # Quality metrics
    tempo_stability: Optional[float] = None
    beat_consistency: Optional[float] = None
    onset_strength: Optional[float] = None
    
    def __post_init__(self):
        """Validate BPM result after initialization."""
        # Validate BPM range
        if not (20.0 <= self.bpm <= 300.0):
            raise BPMDetectionError(
                f"BPM {self.bpm:.2f} outside valid range [20, 300]",
                "INVALID_BPM_RANGE",
                {"bpm": self.bpm}
            )
        
        # Validate confidence
        if not (0.0 <= self.confidence <= 1.0):
            raise BPMDetectionError(
                f"Confidence {self.confidence:.3f} outside valid range [0, 1]",
                "INVALID_CONFIDENCE",
                {"confidence": self.confidence}
            )
        
        # Validate finite values
        if not np.isfinite(self.bpm) or not np.isfinite(self.confidence):
            raise BPMDetectionError(
                "BPM or confidence contains non-finite values",
                "NON_FINITE_BPM_DATA",
                {"bpm": self.bpm, "confidence": self.confidence}
            )
        
        # Validate optional arrays
        for attr_name in ['tempo_track', 'beat_times', 'onset_times']:
            attr_value = getattr(self, attr_name)
            if attr_value is not None:
                if not isinstance(attr_value, np.ndarray):
                    raise BPMDetectionError(
                        f"{attr_name} must be numpy array or None",
                        "INVALID_ARRAY_TYPE",
                        {"attribute": attr_name, "type": type(attr_value).__name__}
                    )
                
                if not np.all(np.isfinite(attr_value)):
                    raise BPMDetectionError(
                        f"{attr_name} contains non-finite values",
                        "NON_FINITE_ARRAY_DATA",
                        {"attribute": attr_name}
                    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "bpm": self.bpm,
            "confidence": self.confidence,
            "method": self.method,
            "sample_rate": self.sample_rate,
            "computation_time_ms": self.computation_time_ms,
            "tempo_stability": self.tempo_stability,
            "beat_consistency": self.beat_consistency,
            "onset_strength": self.onset_strength
        }


class AudioAnalysisMetrics:
    """Comprehensive metrics tracking for audio analysis operations."""
    
    def __init__(self):
        self.operation_times: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.error_counts: Dict[str, int] = defaultdict(int)
        self.cache_hits: Dict[str, int] = defaultdict(int)
        self.cache_misses: Dict[str, int] = defaultdict(int)
        self.total_operations = 0
        self.start_time = time.time()
    
    def record_operation(self, operation: str, duration_ms: float, cache_hit: bool = False):
        """Record operation metrics."""
        self.operation_times[operation].append(duration_ms)
        self.total_operations += 1
        
        if cache_hit:
            self.cache_hits[operation] += 1
        else:
            self.cache_misses[operation] += 1
    
    def record_error(self, operation: str, error_type: str):
        """Record error metrics."""
        self.error_counts[f"{operation}_{error_type}"] += 1
    
    def get_summary(self) -> Dict[str, Any]:
        """Get comprehensive metrics summary."""
        summary = {
            "uptime_seconds": time.time() - self.start_time,
            "total_operations": self.total_operations,
            "operation_stats": {},
            "error_summary": dict(self.error_counts),
            "cache_stats": {}
        }
        
        # Operation statistics
        for operation, times in self.operation_times.items():
            if times:
                times_array = np.array(times)
                summary["operation_stats"][operation] = {
                    "count": len(times),
                    "mean_ms": float(np.mean(times_array)),
                    "std_ms": float(np.std(times_array)),
                    "min_ms": float(np.min(times_array)),
                    "max_ms": float(np.max(times_array)),
                    "p95_ms": float(np.percentile(times_array, 95)),
                    "p99_ms": float(np.percentile(times_array, 99))
                }
        
        # Cache statistics
        for operation in set(list(self.cache_hits.keys()) + list(self.cache_misses.keys())):
            hits = self.cache_hits.get(operation, 0)
            misses = self.cache_misses.get(operation, 0)
            total = hits + misses
            
            if total > 0:
                summary["cache_stats"][operation] = {
                    "hit_rate": hits / total,
                    "hits": hits,
                    "misses": misses,
                    "total": total
                }
        
        return summary


def quantum_audio_validator(
    min_length: float = MIN_AUDIO_LENGTH,
    max_length: float = MAX_AUDIO_LENGTH,
    tolerance: float = EPSILON_TOLERANCE
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorator for quantum precision validation of audio operations."""
    
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            try:
                # Validate input arguments
                for arg in args:
                    if isinstance(arg, np.ndarray):
                        if not np.all(np.isfinite(arg)):
                            raise AudioValidationError(
                                "Non-finite values detected in input to quantum audio operation",
                                "NON_FINITE_AUDIO",
                                {"tolerance": tolerance, "input_shape": arg.shape}
                            )
                for key, value in kwargs.items():
                    if isinstance(value, np.ndarray):
                        if not np.all(np.isfinite(value)):
                            raise AudioValidationError(
                                "Non-finite values detected in input to quantum audio operation",
                                "NON_FINITE_AUDIO",
                                {"tolerance": tolerance, "input_shape": value.shape}
                            )

                result = await func(*args, **kwargs)
                
                # Validate audio results
                if isinstance(result, (SpectralFeatures, BPMResult)):
                    # Results are already validated in their __post_init__ methods
                    pass
                elif isinstance(result, np.ndarray):
                    if not np.all(np.isfinite(result)):
                        raise AudioAnalysisError(
                            "Audio analysis produced non-finite values",
                            "NON_FINITE_RESULT",
                            {"tolerance": tolerance, "result_shape": result.shape}
                        )
                
                return result
                
            except Exception as e:
                if isinstance(e, (AudioAnalysisError, AssertionError)):
                    raise
                raise AudioAnalysisError(
                    f"Quantum audio validation failed: {str(e)}",
                    "VALIDATION_ERROR",
                    {"original_error": str(e), "tolerance": tolerance}
                )
        
        return wrapper
    return decorator


class AudioCache:
    """High-performance cache for audio analysis results with TTL and LRU eviction."""
    
    def __init__(self, max_size: int = 500, ttl_seconds: int = CACHE_TTL_SECONDS, ttl: Optional[int] = None):
        """Initialize cache with size and TTL limits."""
        self.max_size = max_size
        self.ttl_seconds = ttl if ttl is not None else ttl_seconds
        self.cache: Dict[str, Tuple[Any, float]] = {}
        self.access_times: Dict[str, float] = {}
        self.lock = asyncio.Lock()
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    @property
    def _cache(self) -> Dict[str, Tuple[Any, float]]:
        """Expose cache dictionary for backward and test compatibility."""
        return self.cache

    def put(self, key: str, value: Any) -> None:
        """Directly store a key-value pair in cache synchronously for backward and test compatibility."""
        current_time = time.time()
        
        # Evict expired entries
        expired_keys = [
            k for k, (_, timestamp) in self.cache.items()
            if current_time - timestamp > self.ttl_seconds
        ]
        for k in expired_keys:
            self.cache.pop(k, None)
            self.access_times.pop(k, None)
            
        # Evict LRU if at capacity
        if len(self.cache) >= self.max_size and key not in self.cache:
            if self.access_times:
                lru_key = min(self.access_times.items(), key=lambda x: x[1])[0]
                self.cache.pop(lru_key, None)
                self.access_times.pop(lru_key, None)
                
        self.cache[key] = (value, current_time)
        self.access_times[key] = current_time
    
    def _generate_key(self, audio: AudioSignal, **kwargs) -> str:
        """Generate cache key from audio signal and parameters."""
        hasher = hashlib.sha256()
        
        # Hash audio content (first and last 1000 samples for efficiency)
        if len(audio) > 2000:
            hash_audio = np.concatenate([audio[:1000], audio[-1000:]])
        else:
            hash_audio = audio
        
        hasher.update(hash_audio.tobytes())
        hasher.update(f"len:{len(audio)}".encode())
        
        # Hash parameters
        for key, value in sorted(kwargs.items()):
            hasher.update(f"{key}:{value}".encode())
        
        return hasher.hexdigest()
    
    def get(self, audio: Union[AudioSignal, str], **kwargs) -> Any:
        """Get cached result if available and valid. Supports sync direct key get."""
        if isinstance(audio, str):
            key = audio
            if key not in self.cache:
                return None
            return self.cache[key][0]
            
        async def _get_async() -> Optional[Any]:
            key = self._generate_key(audio, **kwargs)
            async with self.lock:
                if key not in self.cache:
                    return None
                
                result, timestamp = self.cache[key]
                current_time = time.time()
                
                # Check TTL
                if current_time - timestamp > self.ttl_seconds:
                    del self.cache[key]
                    if key in self.access_times:
                        del self.access_times[key]
                    return None
                
                # Update access time
                self.access_times[key] = current_time
                return result
        return _get_async()
    
    def set(self, audio: Union[AudioSignal, str], result: Any, **kwargs) -> Any:
        """Store result in cache with eviction if necessary. Supports sync direct key set."""
        if isinstance(audio, str):
            key = audio
            self.cache[key] = (result, time.time())
            self.access_times[key] = time.time()
            return
            
        async def _set_async() -> None:
            key = self._generate_key(audio, **kwargs)
            current_time = time.time()
            
            async with self.lock:
                # Evict expired entries
                await self._evict_expired()
                
                # Evict LRU if at capacity
                if len(self.cache) >= self.max_size and key not in self.cache:
                    await self._evict_lru()
                
                # Store result
                self.cache[key] = (result, current_time)
                self.access_times[key] = current_time
        return _set_async()
    
    async def _evict_expired(self) -> None:
        """Remove expired cache entries."""
        current_time = time.time()
        expired_keys = [
            key for key, (_, timestamp) in self.cache.items()
            if current_time - timestamp > self.ttl_seconds
        ]
        
        for key in expired_keys:
            del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]
    
    async def _evict_lru(self) -> None:
        """Remove least recently used cache entry."""
        if not self.access_times:
            return
        
        lru_key = min(self.access_times.items(), key=lambda x: x[1])[0]
        del self.cache[lru_key]
        del self.access_times[lru_key]


class QuantumSpectralAnalyzer:
    """
    Production-ready spectral analyzer with comprehensive error handling,
    quantum precision validation, and async performance optimization.
    """
    
    def __init__(
        self,
        default_sample_rate: int = DEFAULT_SAMPLE_RATE,
        default_n_fft: int = 2048,
        default_hop_length: int = 512,
        cache_size: int = 500,
        max_workers: int = 4,
        enable_caching: bool = True
    ):
        """
        Initialize quantum spectral analyzer.
        
        Args:
            default_sample_rate: Default sample rate for analysis
            default_n_fft: Default FFT window size
            default_hop_length: Default hop length for STFT
            cache_size: Maximum cache size for analysis results
            max_workers: Maximum thread pool workers for CPU-bound tasks
            enable_caching: Whether to enable result caching
        """
        self.default_sample_rate = default_sample_rate
        self.default_n_fft = default_n_fft
        self.default_hop_length = default_hop_length
        self.max_workers = max_workers
        self.enable_caching = enable_caching
        
        # Initialize components
        self.cache = AudioCache(max_size=cache_size) if enable_caching else None
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.metrics = AudioAnalysisMetrics()
        
        # Logging
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        
        # Validate initialization parameters
        assert MIN_SAMPLE_RATE <= default_sample_rate <= MAX_SAMPLE_RATE, \
            f"Invalid sample rate: {default_sample_rate}"
        assert default_n_fft > 0 and (default_n_fft & (default_n_fft - 1)) == 0, \
            f"n_fft must be power of 2: {default_n_fft}"
        assert 0 < default_hop_length <= default_n_fft, \
            f"Invalid hop length: {default_hop_length}"
    
    async def _validate_audio_input(
        self, 
        audio: Any, 
        sample_rate: Optional[int] = None
    ) -> Tuple[AudioSignal, int]:
        """Validate and convert audio input with quantum precision checks."""
        # Type conversion
        if not isinstance(audio, np.ndarray):
            try:
                audio = np.asarray(audio, dtype=np.float64)
            except Exception as e:
                raise AudioValidationError(
                    f"Cannot convert audio to numpy array: {str(e)}",
                    "AUDIO_CONVERSION_ERROR",
                    {"input_type": type(audio).__name__}
                )
        
        # Dimensionality validation
        if audio.ndim == 2:
            if audio.shape[0] == 1:
                audio = audio.flatten()
            elif audio.shape[1] == 1:
                audio = audio.flatten()
            else:
                # Convert stereo to mono
                audio = np.mean(audio, axis=1)
                self.logger.warning("Converted stereo audio to mono")
        elif audio.ndim != 1:
            raise AudioValidationError(
                f"Expected 1D or 2D audio, got shape {audio.shape}",
                "INVALID_AUDIO_DIMENSIONS",
                {"shape": audio.shape}
            )
        
        # Sample rate validation
        if sample_rate is None:
            sample_rate = self.default_sample_rate
        elif not (MIN_SAMPLE_RATE <= sample_rate <= MAX_SAMPLE_RATE):
            raise AudioValidationError(
                f"Sample rate {sample_rate} outside valid range "
                f"[{MIN_SAMPLE_RATE}, {MAX_SAMPLE_RATE}]",
                "INVALID_SAMPLE_RATE",
                {"sample_rate": sample_rate}
            )
        
        # Check for finite values
        if not np.all(np.isfinite(audio)):
            finite_ratio = np.sum(np.isfinite(audio)) / len(audio)
            raise AudioValidationError(
                f"Audio contains non-finite values (finite ratio: {finite_ratio:.3f})",
                "NON_FINITE_AUDIO",
                {
                    "finite_ratio": float(finite_ratio),
                    "has_nan": bool(np.any(np.isnan(audio))),
                    "has_inf": bool(np.any(np.isinf(audio))),
                    "length": len(audio)
                }
            )

        # Length validation
        duration = len(audio) / sample_rate
        if duration < MIN_AUDIO_LENGTH:
            raise AudioValidationError(
                f"Audio too short: {duration:.3f}s < {MIN_AUDIO_LENGTH}s",
                "AUDIO_TOO_SHORT",
                {"duration": duration, "length": len(audio)}
            )
        elif duration > MAX_AUDIO_LENGTH:
            raise AudioValidationError(
                f"Audio too long: {duration:.1f}s > {MAX_AUDIO_LENGTH}s",
                "AUDIO_TOO_LONG",
                {"duration": duration, "length": len(audio)}
            )
        
        # Check for silence
        if np.max(np.abs(audio)) < EPSILON_TOLERANCE:
            self.logger.warning("Audio signal appears to be silent")
        
        if audio.dtype != np.float64:
            audio = audio.astype(np.float64)
        return audio, sample_rate
    
    @quantum_audio_validator()
    async def analyze_spectrum(
        self,
        audio: AudioSignal,
        sample_rate: Optional[int] = None,
        n_fft: Optional[int] = None,
        hop_length: Optional[int] = None,
        window: str = 'hann',
        compute_phase: bool = False,
        extract_features: bool = True
    ) -> SpectralFeatures:
        """
        Perform comprehensive spectral analysis with quantum precision.
        
        Args:
            audio: Input audio signal
            sample_rate: Audio sample rate
            n_fft: FFT window size
            hop_length: Hop length for STFT
            window: Window function for STFT
            compute_phase: Whether to compute phase information
            extract_features: Whether to extract additional spectral features
            
        Returns:
            SpectralFeatures object with comprehensive analysis results
            
        Raises:
            AudioValidationError: If input validation fails
            SpectralAnalysisError: If spectral analysis fails
        """
        start_time = time.time()
        
        try:
            # Validate input
            audio, sample_rate = await self._validate_audio_input(audio, sample_rate)
            
            # Set analysis parameters
            n_fft = n_fft or self.default_n_fft
            hop_length = hop_length or self.default_hop_length
            
            # Parameter validation
            assert n_fft > 0 and (n_fft & (n_fft - 1)) == 0, f"n_fft must be power of 2: {n_fft}"
            assert 0 < hop_length <= n_fft, f"Invalid hop length: {hop_length}"
            assert window in ['hann', 'hamming', 'blackman', 'bartlett'], f"Invalid window: {window}"
            
            # Check cache
            cache_key_params = {
                'sample_rate': sample_rate,
                'n_fft': n_fft,
                'hop_length': hop_length,
                'window': window,
                'compute_phase': compute_phase,
                'extract_features': extract_features
            }
            
            if self.cache:
                cached_result = await self.cache.get(audio, **cache_key_params)
                if cached_result:
                    duration_ms = (time.time() - start_time) * 1000
                    self.metrics.record_operation("analyze_spectrum", duration_ms, cache_hit=True)
                    self.logger.debug("Returning cached spectral analysis")
                    return cached_result
            
            # Perform analysis in thread pool
            result = await to_thread.run_sync(
                self._analyze_spectrum_sync,
                audio, sample_rate, n_fft, hop_length, window, 
                compute_phase, extract_features
            )
            
            # Cache result
            if self.cache:
                await self.cache.set(audio, result, **cache_key_params)
            
            # Record metrics
            duration_ms = (time.time() - start_time) * 1000
            self.metrics.record_operation("analyze_spectrum", duration_ms, cache_hit=False)
            result.computation_time_ms = duration_ms
            
            self.logger.debug(
                f"Spectral analysis completed: "
                f"duration={duration_ms:.2f}ms, "
                f"freq_bins={len(result.frequencies)}"
            )
            
            return result
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            self.metrics.record_error("analyze_spectrum", type(e).__name__)
            
            if isinstance(e, (AudioAnalysisError, AssertionError)):
                raise
            
            self.logger.error(f"Unexpected error in spectral analysis: {str(e)}")
            raise SpectralAnalysisError(
                f"Spectral analysis failed: {str(e)}",
                "ANALYSIS_ERROR",
                {"original_error": str(e), "duration_ms": duration_ms}
            )
    
    def _analyze_spectrum_sync(
        self,
        audio: AudioSignal,
        sample_rate: int,
        n_fft: int,
        hop_length: int,
        window: str,
        compute_phase: bool,
        extract_features: bool
    ) -> SpectralFeatures:
        """Synchronous spectral analysis implementation."""
        try:
            # Suppress librosa warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                
                # Compute STFT
                stft = librosa.stft(
                    audio,
                    n_fft=n_fft,
                    hop_length=hop_length,
                    window=window,
                    center=True,
                    pad_mode='constant'
                )
                
                # Extract magnitude and frequencies
                magnitudes = np.abs(stft)
                frequencies = librosa.fft_frequencies(sr=sample_rate, n_fft=n_fft)
                
                # Average magnitude across time frames
                avg_magnitudes = np.mean(magnitudes, axis=1)
                
                # Validate results
                if not np.all(np.isfinite(avg_magnitudes)):
                    raise SpectralAnalysisError(
                        "STFT produced non-finite magnitudes",
                        "STFT_ERROR"
                    )
                
                # Initialize result
                result = SpectralFeatures(
                    frequencies=frequencies,
                    magnitudes=avg_magnitudes,
                    sample_rate=sample_rate,
                    n_fft=n_fft,
                    hop_length=hop_length
                )
                
                # Compute phase if requested
                if compute_phase:
                    phases = np.angle(stft)
                    avg_phases = np.mean(phases, axis=1)
                    result.phases = avg_phases
                
                # Extract additional features if requested
                if extract_features:
                    self._extract_spectral_features(audio, sample_rate, result)
                
                return result
                
        except Exception as e:
            if isinstance(e, AudioAnalysisError):
                raise
            raise SpectralAnalysisError(
                f"Synchronous spectral analysis failed: {str(e)}",
                "SYNC_ANALYSIS_ERROR",
                {"original_error": str(e)}
            )
    
    def _extract_spectral_features(
        self, 
        audio: AudioSignal, 
        sample_rate: int, 
        result: SpectralFeatures
    ) -> None:
        """Extract additional spectral features."""
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                
                # Spectral centroid
                centroid = librosa.feature.spectral_centroid(
                    y=audio, sr=sample_rate, hop_length=result.hop_length
                )
                result.spectral_centroid = float(np.mean(centroid))
                
                # Spectral bandwidth
                bandwidth = librosa.feature.spectral_bandwidth(
                    y=audio, sr=sample_rate, hop_length=result.hop_length
                )
                result.spectral_bandwidth = float(np.mean(bandwidth))
                
                # Spectral rolloff
                rolloff = librosa.feature.spectral_rolloff(
                    y=audio, sr=sample_rate, hop_length=result.hop_length
                )
                result.spectral_rolloff = float(np.mean(rolloff))
                
                # Zero crossing rate
                zcr = librosa.feature.zero_crossing_rate(
                    audio, hop_length=result.hop_length
                )
                result.zero_crossing_rate = float(np.mean(zcr))
                
                # MFCC
                mfcc = librosa.feature.mfcc(
                    y=audio, sr=sample_rate, n_mfcc=13, hop_length=result.hop_length
                )
                result.mfcc = np.mean(mfcc, axis=1)
                
                # Chroma
                chroma = librosa.feature.chroma_stft(
                    y=audio, sr=sample_rate, hop_length=result.hop_length
                )
                result.chroma = np.mean(chroma, axis=1)
                
                # Spectral contrast
                contrast = librosa.feature.spectral_contrast(
                    y=audio, sr=sample_rate, hop_length=result.hop_length
                )
                result.spectral_contrast = np.mean(contrast, axis=1)
                
                # Tonnetz
                tonnetz = librosa.feature.tonnetz(
                    y=audio, sr=sample_rate
                )
                result.tonnetz = np.mean(tonnetz, axis=1)
                
                # Validate all features
                for attr_name in ['spectral_centroid', 'spectral_bandwidth', 
                                 'spectral_rolloff', 'zero_crossing_rate']:
                    attr_value = getattr(result, attr_name)
                    if attr_value is not None and not np.isfinite(attr_value):
                        raise SpectralAnalysisError(
                            f"Non-finite value in {attr_name}: {attr_value}",
                            "NON_FINITE_FEATURE",
                            {"feature": attr_name, "value": attr_value}
                        )
                
                for attr_name in ['mfcc', 'chroma', 'spectral_contrast', 'tonnetz']:
                    attr_value = getattr(result, attr_name)
                    if attr_value is not None and not np.all(np.isfinite(attr_value)):
                        raise SpectralAnalysisError(
                            f"Non-finite values in {attr_name}",
                            "NON_FINITE_FEATURE_ARRAY",
                            {"feature": attr_name}
                        )
                
        except Exception as e:
            if isinstance(e, AudioAnalysisError):
                raise
            raise SpectralAnalysisError(
                f"Feature extraction failed: {str(e)}",
                "FEATURE_EXTRACTION_ERROR",
                {"original_error": str(e)}
            )
            
    async def cleanup(self) -> None:
        """Clean up thread executor."""
        if hasattr(self, 'executor') and self.executor:
            self.executor.shutdown(wait=False)


class QuantumBPMDetector:
    """
    Production-ready BPM detector with comprehensive error handling,
    quantum precision validation, and async performance optimization.
    """
    
    def __init__(
        self,
        default_sample_rate: int = DEFAULT_SAMPLE_RATE,
        cache_size: int = 500,
        max_workers: int = 4,
        enable_caching: bool = True
    ):
        """
        Initialize quantum BPM detector.
        
        Args:
            default_sample_rate: Default sample rate for analysis
            cache_size: Maximum cache size for BPM results
            max_workers: Maximum thread pool workers for CPU-bound tasks
            enable_caching: Whether to enable result caching
        """
        self.default_sample_rate = default_sample_rate
        self.max_workers = max_workers
        self.enable_caching = enable_caching
        
        # Initialize components
        self.cache = AudioCache(max_size=cache_size) if enable_caching else None
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.metrics = AudioAnalysisMetrics()
        
        # Logging
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        
        # Validate initialization parameters
        assert MIN_SAMPLE_RATE <= default_sample_rate <= MAX_SAMPLE_RATE, \
            f"Invalid sample rate: {default_sample_rate}"
    
    @quantum_audio_validator()
    async def detect_bpm(
        self,
        audio: AudioSignal,
        sample_rate: Optional[int] = None,
        method: str = 'librosa',
        tempo_prior: Optional[float] = None,
        max_tempo: float = 300.0,
        aggregate_beat_times: bool = False,
        spectral_features: Optional[Any] = None
    ) -> BPMResult:
        """
        Detect BPM with quantum precision and comprehensive error handling.
        
        Args:
            audio: Input audio signal
            sample_rate: Audio sample rate
            method: BPM detection method ('librosa', 'aubio', 'essentia')
            tempo_prior: Prior tempo estimate (optional)
            max_tempo: Maximum allowed tempo
            aggregate_beat_times: Whether to aggregate beat times from track
            
        Returns:
            BPMResult object with comprehensive detection results
            
        Raises:
            AudioValidationError: If input validation fails
            BPMDetectionError: If BPM detection fails
        """
        start_time = time.time()
        
        try:
            # Validate input using spectral analyzer validation
            analyzer = QuantumSpectralAnalyzer()
            audio, sample_rate = await analyzer._validate_audio_input(audio, sample_rate)
            
            # Method validation
            if method not in ['librosa', 'aubio', 'essentia']:
                raise BPMDetectionError(
                    f"Unsupported BPM detection method: {method}",
                    "INVALID_METHOD",
                    {"method": method, "supported": ['librosa', 'aubio', 'essentia']}
                )
            
            # Parameter validation
            if tempo_prior is not None:
                if not (20.0 <= tempo_prior <= 300.0):
                    raise BPMDetectionError(
                        f"Tempo prior {tempo_prior} outside valid range [20, 300]",
                        "INVALID_TEMPO_PRIOR",
                        {"tempo_prior": tempo_prior}
                    )
            
            if not (60.0 <= max_tempo <= 300.0):
                raise BPMDetectionError(
                    f"Max tempo {max_tempo} outside valid range [60, 300]",
                    "INVALID_MAX_TEMPO",
                    {"max_tempo": max_tempo}
                )
            
            # Check cache
            cache_key_params = {
                'sample_rate': sample_rate,
                'method': method,
                'tempo_prior': tempo_prior,
                'max_tempo': max_tempo,
                'aggregate_beat_times': aggregate_beat_times
            }
            
            if self.cache:
                cached_result = await self.cache.get(audio, **cache_key_params)
                if cached_result:
                    duration_ms = (time.time() - start_time) * 1000
                    self.metrics.record_operation("detect_bpm", duration_ms, cache_hit=True)
                    self.logger.debug("Returning cached BPM detection")
                    return cached_result
            
            # Perform detection in thread pool
            result = await to_thread.run_sync(
                self._detect_bpm_sync,
                audio, sample_rate, method, tempo_prior, max_tempo, aggregate_beat_times
            )
            
            # Cache result
            if self.cache:
                await self.cache.set(audio, result, **cache_key_params)
            
            # Record metrics
            duration_ms = (time.time() - start_time) * 1000
            self.metrics.record_operation("detect_bpm", duration_ms, cache_hit=False)
            result.computation_time_ms = duration_ms
            
            self.logger.debug(
                f"BPM detection completed: "
                f"bpm={result.bpm:.2f}, "
                f"confidence={result.confidence:.3f}, "
                f"duration={duration_ms:.2f}ms"
            )
            
            return result
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            self.metrics.record_error("detect_bpm", type(e).__name__)
            
            if isinstance(e, (AudioAnalysisError, AssertionError)):
                raise
            
            self.logger.error(f"Unexpected error in BPM detection: {str(e)}")
            raise BPMDetectionError(
                f"BPM detection failed: {str(e)}",
                "DETECTION_ERROR",
                {"original_error": str(e), "duration_ms": duration_ms}
            )
    
    def _detect_bpm_sync(
        self,
        audio: AudioSignal,
        sample_rate: int,
        method: str,
        tempo_prior: Optional[float],
        max_tempo: float,
        aggregate_beat_times: bool
    ) -> BPMResult:
        """Synchronous BPM detection implementation."""
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                
                if method == 'librosa':
                    return self._detect_bpm_librosa(
                        audio, sample_rate, tempo_prior, max_tempo, aggregate_beat_times
                    )
                elif method == 'aubio':
                    return self._detect_bpm_aubio(
                        audio, sample_rate, tempo_prior, max_tempo, aggregate_beat_times
                    )
                elif method == 'essentia':
                    return self._detect_bpm_essentia(
                        audio, sample_rate, tempo_prior, max_tempo, aggregate_beat_times
                    )
                else:
                    raise BPMDetectionError(
                        f"Method {method} not implemented",
                        "METHOD_NOT_IMPLEMENTED",
                        {"method": method}
                    )
                    
        except Exception as e:
            if isinstance(e, AudioAnalysisError):
                raise
            raise BPMDetectionError(
                f"Synchronous BPM detection failed: {str(e)}",
                "SYNC_DETECTION_ERROR",
                {"original_error": str(e)}
            )
    
    def _detect_bpm_librosa(
        self,
        audio: AudioSignal,
        sample_rate: int,
        tempo_prior: Optional[float],
        max_tempo: float,
        aggregate_beat_times: bool
    ) -> BPMResult:
        """Librosa-based BPM detection."""
        try:
            # Onset detection
            onset_frames = librosa.onset.onset_detect(
                y=audio,
                sr=sample_rate,
                units='frames'
            )
            
            # Convert to time
            onset_times = librosa.frames_to_time(
                onset_frames,
                sr=sample_rate
            )
            
            # Beat tracking
            tempo, beat_frames = librosa.beat.beat_track(
                y=audio,
                sr=sample_rate,
                prior=tempo_prior,
                trim=False
            )
            
            if isinstance(tempo, np.ndarray):
                tempo = float(tempo[0])
            else:
                tempo = float(tempo)
            
            # Convert beat frames to times
            beat_times = librosa.frames_to_time(
                beat_frames,
                sr=sample_rate
            )
            
            # Validate tempo
            if not np.isfinite(tempo) or tempo <= 0:
                raise BPMDetectionError(
                    f"Invalid tempo detected: {tempo}",
                    "INVALID_TEMPO_LIBROSA",
                    {"tempo": tempo}
                )
            
            # Calculate confidence based on beat consistency
            if len(beat_times) > 1:
                beat_intervals = np.diff(beat_times)
                tempo_stability = 1.0 - (np.std(beat_intervals) / np.mean(beat_intervals))
                tempo_stability = max(0.0, min(1.0, tempo_stability))
                
                # Onset strength
                onset_strength = librosa.onset.onset_strength(
                    y=audio, sr=sample_rate
                )
                onset_strength_mean = np.mean(onset_strength)
                
                # Combined confidence
                confidence = (tempo_stability * 0.7 + 
                             min(1.0, onset_strength_mean / 0.1) * 0.3)
            else:
                confidence = 0.1  # Low confidence for insufficient beats
                tempo_stability = 0.0
                onset_strength_mean = 0.0
            
            return BPMResult(
                bpm=float(tempo),
                confidence=float(confidence),
                beat_times=beat_times if aggregate_beat_times else None,
                onset_times=onset_times,
                method='librosa',
                sample_rate=sample_rate,
                tempo_stability=float(tempo_stability),
                onset_strength=float(onset_strength_mean)
            )
            
        except Exception as e:
            if isinstance(e, AudioAnalysisError):
                raise
            raise BPMDetectionError(
                f"Librosa BPM detection failed: {str(e)}",
                "LIBROSA_ERROR",
                {"original_error": str(e)}
            )
    
    def _detect_bpm_aubio(self, *args, **kwargs) -> BPMResult:
        """Aubio-based BPM detection (placeholder for future implementation)."""
        raise BPMDetectionError(
            "Aubio BPM detection not yet implemented",
            "METHOD_NOT_IMPLEMENTED",
            {"method": "aubio"}
        )
    
    def _detect_bpm_essentia(self, *args, **kwargs) -> BPMResult:
        """Essentia-based BPM detection (placeholder for future implementation)."""
        raise BPMDetectionError(
            "Essentia BPM detection not yet implemented",
            "METHOD_NOT_IMPLEMENTED",
            {"method": "essentia"}
        )
    
    async def get_metrics(self) -> Dict[str, Any]:
        """Get comprehensive BPM detector metrics."""
        return self.metrics.get_summary()
    
    async def cleanup(self) -> None:
        """Clean up resources."""
        if self.executor:
            self.executor.shutdown(wait=True)
        
        self.logger.info("Quantum BPM detector cleaned up")


# Comprehensive usage example
async def main():
    """Example usage of the quantum audio analyzers."""
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Initialize analyzers
    spectral_analyzer = QuantumSpectralAnalyzer(
        cache_size=100,
        max_workers=2,
        enable_caching=True
    )
    
    bpm_detector = QuantumBPMDetector(
        cache_size=100,
        max_workers=2,
        enable_caching=True
    )
    
    try:
        # Generate sample audio (sine wave at 440 Hz)
        sample_rate = 22050
        duration = 5.0  # 5 seconds
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio = 0.5 * np.sin(2 * np.pi * 440 * t) + 0.2 * np.random.randn(len(t))
        
        print(f"Generated audio: {len(audio)} samples at {sample_rate} Hz")
        
        # Spectral analysis
        spectral_features = await spectral_analyzer.analyze_spectrum(
            audio=audio,
            sample_rate=sample_rate,
            extract_features=True
        )
        
        print(f"Spectral analysis completed:")
        print(f"  Spectral centroid: {spectral_features.spectral_centroid:.2f} Hz")
        print(f"  Spectral bandwidth: {spectral_features.spectral_bandwidth:.2f} Hz")
        print(f"  Zero crossing rate: {spectral_features.zero_crossing_rate:.6f}")
        print(f"  Computation time: {spectral_features.computation_time_ms:.2f} ms")
        
        # BPM detection
        bpm_result = await bpm_detector.detect_bpm(
            audio=audio,
            sample_rate=sample_rate,
            method='librosa',
            aggregate_beat_times=True
        )
        
        print(f"BPM detection completed:")
        print(f"  BPM: {bpm_result.bpm:.2f}")
        print(f"  Confidence: {bpm_result.confidence:.3f}")
        print(f"  Tempo stability: {bpm_result.tempo_stability:.3f}")
        print(f"  Computation time: {bpm_result.computation_time_ms:.2f} ms")
        
        # Get metrics
        spectral_metrics = spectral_analyzer.metrics.get_summary()
        bpm_metrics = await bpm_detector.get_metrics()
        
        print(f"Analyzer metrics:")
        print(f"  Total operations: {spectral_metrics['total_operations']}")
        print(f"  Cache hit rates: {spectral_metrics.get('cache_stats', {})}")
        
    except AudioAnalysisError as e:
        print(f"Audio analysis error: {e.error_code} - {str(e)}")
        print(f"Error details: {e.details}")
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
    finally:
        await spectral_analyzer.cleanup()
        await bpm_detector.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
