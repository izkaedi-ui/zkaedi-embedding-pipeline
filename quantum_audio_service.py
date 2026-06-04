"""
Quantum-Precision Audio Processing Service
==========================================

A production-ready, modular audio processing service with comprehensive type safety,
pluggable backends, dynamic configuration, and quantum-precision validation.

Author: Audio AI Engineering Team
Version: 2.0.0
"""

import asyncio
import hashlib
import inspect
import json
import logging
import threading
import time
import warnings
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager, contextmanager
from dataclasses import asdict, dataclass, field
from enum import Enum, auto
from functools import lru_cache, wraps
from pathlib import Path
# Import our quantum precision components
from typing import (TYPE_CHECKING, Any, Awaitable, Callable, Dict, Generic,
                    List, Literal, Optional, Protocol, Set, Tuple, Type,
                    TypeVar, Union, runtime_checkable)

import aiofiles
import librosa
import numpy as np
import numpy.typing as npt
import psutil
import resampy
import soundfile as sf
import tomli
import yaml
from anyio import to_thread
from pydantic import BaseModel, Field, field_validator, ValidationInfo
from pydantic.config import ConfigDict

if TYPE_CHECKING:
    from async_audio_analyzers import (BPMResult, QuantumBPMDetector,
                                       QuantumSpectralAnalyzer,
                                       SpectralFeatures)
    from embedding_pipeline import (ProcessingMetrics,
                                    QuantumEmbeddingExtractor)
    from error_healing_framework import (ErrorContext, ErrorHealingEngine,
                                         QuantumAudioError)


# Type definitions for quantum precision
FloatArray = npt.NDArray[np.floating]
AudioSignal = npt.NDArray[np.floating]
ProcessingResult = Dict[str, Any]

T = TypeVar('T')
R = TypeVar('R')
ConfigType = TypeVar('ConfigType', bound=BaseModel)

# Constants
SUPPORTED_AUDIO_FORMATS = {'.wav', '.mp3', '.flac', '.ogg', '.m4a', '.aac'}
DEFAULT_SAMPLE_RATE = 22050
MIN_SAMPLE_RATE = 8000
MAX_SAMPLE_RATE = 192000
MAX_AUDIO_DURATION = 600.0  # 10 minutes
MIN_AUDIO_DURATION = 0.1   # 100ms
EPSILON_TOLERANCE = 1e-12


class AudioFormat(Enum):
    """Supported audio formats with metadata."""
    
    WAV = ("wav", "audio/wav", True, "Uncompressed PCM")
    MP3 = ("mp3", "audio/mpeg", False, "MPEG Audio Layer III")
    FLAC = ("flac", "audio/flac", True, "Free Lossless Audio Codec")
    OGG = ("ogg", "audio/ogg", False, "Ogg Vorbis")
    M4A = ("m4a", "audio/mp4", False, "MPEG-4 Audio")
    AAC = ("aac", "audio/aac", False, "Advanced Audio Coding")
    
    def __init__(self, extension: str, mime_type: str, lossless: bool, description: str):
        self.extension = extension
        self.mime_type = mime_type
        self.lossless = lossless
        self.description = description


class ProcessingBackend(Enum):
    """Available processing backends."""
    
    LIBROSA = "librosa"
    ESSENTIA = "essentia"
    AUBIO = "aubio"
    TENSORFLOW = "tensorflow"
    PYTORCH = "pytorch"


class ProcessingMode(Enum):
    """Processing mode configurations."""
    
    FAST = "fast"           # Optimized for speed
    BALANCED = "balanced"   # Balance of speed and quality
    QUALITY = "quality"     # Optimized for quality
    PRECISION = "precision" # Maximum precision


# Configuration Models with Pydantic validation
class AudioConfig(BaseModel):
    """Audio processing configuration with validation."""
    
    model_config = ConfigDict(
        extra='forbid',
        validate_assignment=True,
        use_enum_values=True
    )
    
    sample_rate: int = Field(
        default=DEFAULT_SAMPLE_RATE,
        ge=MIN_SAMPLE_RATE,
        le=MAX_SAMPLE_RATE,
        description="Target sample rate for processing"
    )
    
    max_duration: float = Field(
        default=MAX_AUDIO_DURATION,
        gt=0,
        le=3600,
        description="Maximum audio duration in seconds"
    )
    
    min_duration: float = Field(
        default=MIN_AUDIO_DURATION,
        gt=0,
        description="Minimum audio duration in seconds"
    )
    
    normalize_audio: bool = Field(
        default=True,
        description="Whether to normalize audio amplitude"
    )
    
    remove_silence: bool = Field(
        default=False,
        description="Whether to remove leading/trailing silence"
    )
    
    mono_conversion: bool = Field(
        default=True,
        description="Convert stereo to mono"
    )
    
    supported_formats: Set[str] = Field(
        default_factory=lambda: {fmt.extension for fmt in AudioFormat},
        description="Supported audio file formats"
    )
    
    @field_validator('supported_formats')
    @classmethod
    def validate_formats(cls, v):
        """Validate supported formats."""
        valid_formats = {fmt.extension for fmt in AudioFormat}
        invalid = v - valid_formats
        if invalid:
            raise ValueError(f"Unsupported formats: {invalid}")
        return v


class SpectralConfig(BaseModel):
    """Spectral analysis configuration."""
    
    model_config = ConfigDict(extra='forbid', validate_assignment=True)
    
    n_fft: int = Field(
        default=2048,
        gt=0,
        description="FFT window size (must be power of 2)"
    )
    
    hop_length: int = Field(
        default=512,
        gt=0,
        description="Hop length for STFT"
    )
    
    window: Literal['hann', 'hamming', 'blackman', 'bartlett'] = Field(
        default='hann',
        description="Window function for STFT"
    )
    
    compute_phase: bool = Field(
        default=False,
        description="Whether to compute phase information"
    )
    
    extract_features: bool = Field(
        default=True,
        description="Whether to extract additional spectral features"
    )
    
    mfcc_coefficients: int = Field(
        default=13,
        ge=1,
        le=26,
        description="Number of MFCC coefficients"
    )
    
    @field_validator('n_fft')
    @classmethod
    def validate_n_fft(cls, v):
        """Validate n_fft is power of 2."""
        if v & (v - 1) != 0:
            raise ValueError(f"n_fft must be power of 2, got {v}")
        return v
    
    @field_validator('hop_length')
    @classmethod
    def validate_hop_length(cls, v, info: ValidationInfo):
        """Validate hop_length relative to n_fft."""
        n_fft = info.data.get('n_fft')
        if n_fft is not None and v > n_fft:
            raise ValueError(f"hop_length ({v}) must be <= n_fft ({n_fft})")
        return v


class BPMConfig(BaseModel):
    """BPM detection configuration."""
    
    model_config = ConfigDict(extra='forbid', validate_assignment=True)
    
    method: Literal['librosa', 'aubio', 'essentia'] = Field(
        default='librosa',
        description="BPM detection method"
    )
    
    tempo_prior: Optional[float] = Field(
        default=None,
        ge=20.0,
        le=300.0,
        description="Prior tempo estimate"
    )
    
    max_tempo: float = Field(
        default=300.0,
        ge=60.0,
        le=300.0,
        description="Maximum allowed tempo"
    )
    
    aggregate_beat_times: bool = Field(
        default=False,
        description="Whether to aggregate beat times from track"
    )
    
    confidence_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimum confidence threshold for BPM detection"
    )


class EmbeddingConfig(BaseModel):
    """Embedding extraction configuration."""
    
    model_config = ConfigDict(extra='forbid', validate_assignment=True)
    
    normalize: bool = Field(
        default=True,
        description="Whether to apply L2 normalization"
    )
    
    cache_size: int = Field(
        default=1000,
        ge=0,
        description="Maximum cache size for embeddings"
    )
    
    enable_caching: bool = Field(
        default=True,
        description="Whether to enable embedding caching"
    )
    
    normalization_tolerance: float = Field(
        default=1e-6,
        gt=0,
        description="Tolerance for normalization validation"
    )
    
    model_path: Optional[Path] = Field(
        default=None,
        description="Path to pre-fitted processing pipeline"
    )
    
    scaler_path: Optional[Path] = Field(
        default=None,
        description="Path to pre-fitted StandardScaler"
    )
    
    pca_path: Optional[Path] = Field(
        default=None,
        description="Path to pre-fitted PCA model"
    )


class PerformanceConfig(BaseModel):
    """Performance and resource configuration."""
    
    model_config = ConfigDict(extra='forbid', validate_assignment=True, use_enum_values=True)
    
    max_workers: int = Field(
        default=4,
        ge=1,
        le=32,
        description="Maximum thread pool workers"
    )
    
    processing_mode: ProcessingMode = Field(
        default=ProcessingMode.BALANCED,
        description="Processing mode (speed vs quality tradeoff)"
    )
    
    backend_preference: List[ProcessingBackend] = Field(
        default_factory=lambda: [ProcessingBackend.LIBROSA],
        description="Preferred processing backends in order"
    )
    
    memory_limit_mb: Optional[int] = Field(
        default=None,
        gt=0,
        description="Memory limit in MB (None for no limit)"
    )
    
    timeout_seconds: float = Field(
        default=300.0,
        gt=0,
        description="Processing timeout in seconds"
    )
    
    enable_profiling: bool = Field(
        default=False,
        description="Whether to enable performance profiling"
    )


class ServiceConfig(BaseModel):
    """Main service configuration."""
    
    model_config = ConfigDict(extra='forbid', validate_assignment=True)
    
    audio: AudioConfig = Field(default_factory=AudioConfig)
    spectral: SpectralConfig = Field(default_factory=SpectralConfig)
    bpm: BPMConfig = Field(default_factory=BPMConfig)
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    performance: PerformanceConfig = Field(default_factory=PerformanceConfig)
    
    # Service metadata
    service_name: str = Field(default="quantum-audio-service")
    version: str = Field(default="2.0.0")
    debug: bool = Field(default=False)
    
    # Logging configuration
    log_level: Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'] = Field(
        default='INFO'
    )
    
    log_format: str = Field(
        default='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


# Protocol definitions for pluggable backends
@runtime_checkable
class AudioLoaderProtocol(Protocol):
    """Protocol for audio loading backends."""
    
    async def load_audio(
        self, 
        file_path: Union[str, Path], 
        target_sr: int = DEFAULT_SAMPLE_RATE,
        mono: bool = True
    ) -> Tuple[AudioSignal, int]:
        """Load audio file and return signal with sample rate."""
        ...
    
    async def validate_audio_file(self, file_path: Union[str, Path]) -> bool:
        """Validate if file is a valid audio file."""
        ...


@runtime_checkable
class SpectralAnalysisProtocol(Protocol):
    """Protocol for spectral analysis backends."""
    
    async def analyze_spectrum(
        self,
        audio: AudioSignal,
        sample_rate: int,
        config: SpectralConfig
    ) -> 'SpectralFeatures':
        """Perform spectral analysis."""
        ...


@runtime_checkable
class BPMDetectionProtocol(Protocol):
    """Protocol for BPM detection backends."""
    
    async def detect_bpm(
        self,
        audio: AudioSignal,
        sample_rate: int,
        config: BPMConfig
    ) -> 'BPMResult':
        """Detect BPM from audio."""
        ...


@runtime_checkable
class EmbeddingExtractionProtocol(Protocol):
    """Protocol for embedding extraction backends."""
    
    async def extract_embeddings(
        self,
        audio_features: FloatArray,
        config: EmbeddingConfig
    ) -> Tuple[FloatArray, 'ProcessingMetrics']:
        """Extract embeddings from audio features."""
        ...


class AudioLoadResult(np.ndarray):
    """A numpy array subclass that supports tuple unpacking for backward compatibility."""
    def __new__(cls, input_array, sample_rate):
        obj = np.asarray(input_array).view(cls)
        obj.sample_rate = sample_rate
        return obj

    def __array_finalize__(self, obj):
        if obj is None: return
        self.sample_rate = getattr(obj, 'sample_rate', DEFAULT_SAMPLE_RATE)

    def __iter__(self):
        yield self
        yield self.sample_rate


# Backend implementations
class LibrosaAudioLoader:
    """Librosa-based audio loader implementation."""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    async def load_audio(
        self, 
        file_path: Union[str, Path], 
        target_sr: int = DEFAULT_SAMPLE_RATE,
        mono: bool = True
    ) -> Tuple[AudioSignal, int]:
        """Load audio using librosa."""
        def _load_sync() -> Tuple[AudioSignal, int]:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                
                audio, sr = librosa.load(
                    str(file_path),
                    sr=target_sr,
                    mono=mono,
                    dtype=np.float64
                )
                
                # Validate result
                if not np.all(np.isfinite(audio)):
                    raise ValueError("Loaded audio contains non-finite values")
                
                return AudioLoadResult(audio, sr)
        
        return await to_thread.run_sync(_load_sync)
    
    async def validate_audio_file(self, file_path: Union[str, Path]) -> bool:
        """Validate audio file using librosa."""
        try:
            def _validate_sync() -> bool:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    
                    # Try to load just the header
                    duration = librosa.get_duration(path=str(file_path))
                    return duration > 0
            
            return await to_thread.run_sync(_validate_sync)
        except Exception:
            return False


class SoundFileAudioLoader:
    """SoundFile-based audio loader implementation."""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    async def load_audio(
        self, 
        file_path: Union[str, Path], 
        target_sr: int = DEFAULT_SAMPLE_RATE,
        mono: bool = True
    ) -> Tuple[AudioSignal, int]:
        """Load audio using soundfile."""
        def _load_sync() -> Tuple[AudioSignal, int]:
            audio, orig_sr = sf.read(str(file_path), dtype='float64')
            
            # Convert to mono if needed
            if mono and audio.ndim == 2:
                audio = np.mean(audio, axis=1)
            
            # Resample if needed
            if orig_sr != target_sr:
                audio = resampy.resample(audio, orig_sr, target_sr)
            
            # Validate result
            if not np.all(np.isfinite(audio)):
                raise ValueError("Loaded audio contains non-finite values")
            
            return AudioLoadResult(audio, target_sr)
        
        return await to_thread.run_sync(_load_sync)
    
    async def validate_audio_file(self, file_path: Union[str, Path]) -> bool:
        """Validate audio file using soundfile."""
        try:
            def _validate_sync() -> bool:
                info = sf.info(str(file_path))
                return info.frames > 0 and info.samplerate > 0
            
            return await to_thread.run_sync(_validate_sync)
        except Exception:
            return False


# Performance monitoring
@dataclass
class PerformanceMetrics:
    """Comprehensive performance metrics."""
    
    operation: str
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    duration_ms: Optional[float] = None
    memory_before_mb: Optional[float] = None
    memory_after_mb: Optional[float] = None
    memory_peak_mb: Optional[float] = None
    cpu_usage_percent: Optional[float] = None
    cache_hit: bool = False
    error_occurred: bool = False
    
    def finalize(self) -> None:
        """Finalize metrics calculation."""
        if self.end_time is None:
            self.end_time = time.time()
        
        self.duration_ms = (self.end_time - self.start_time) * 1000.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class PerformanceProfiler:
    """Performance profiling utility."""
    
    def __init__(self, enable_profiling: bool = True):
        self.enable_profiling = enable_profiling
        self.metrics_history: deque = deque(maxlen=1000)
        self._metrics_dict: Dict[str, Dict[str, Any]] = {}
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        
    @property
    def enabled(self) -> bool:
        """Get enabled state."""
        return self.enable_profiling
        
    @enabled.setter
    def enabled(self, value: bool) -> None:
        """Set enabled state."""
        self.enable_profiling = value
        
    @property
    def metrics(self) -> Dict[str, Any]:
        """Get metrics dictionary."""
        return self._metrics_dict

    @contextmanager
    def profile(self, operation: str):
        """Synchronous context manager for profiling."""
        if not self.enable_profiling:
            yield
            return
            
        start_time = time.time()
        yield
        duration = time.time() - start_time
        
        if operation not in self._metrics_dict:
            self._metrics_dict[operation] = {"count": 0, "total_time": 0.0}
        self._metrics_dict[operation]["count"] += 1
        self._metrics_dict[operation]["total_time"] += duration

    def profile_function(self, name: str):
        """Decorator for profiling synchronous functions."""
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                with self.profile(name):
                    return func(*args, **kwargs)
            return wrapper
        return decorator

    def profile_async_function(self, name: str):
        """Decorator for profiling asynchronous functions."""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                start_time = time.time()
                res = await func(*args, **kwargs)
                duration = time.time() - start_time
                if name not in self._metrics_dict:
                    self._metrics_dict[name] = {"count": 0, "total_time": 0.0}
                self._metrics_dict[name]["count"] += 1
                self._metrics_dict[name]["total_time"] += duration
                return res
            return wrapper
        return decorator

    def get_metrics(self) -> Dict[str, Any]:
        """Get copy of metrics dictionary."""
        return self._metrics_dict.copy()

    def reset(self) -> None:
        """Reset all metrics."""
        self._metrics_dict.clear()
        self.metrics_history.clear()
    
    @asynccontextmanager
    async def profile_operation(self, operation: str):
        """Context manager for profiling operations."""
        if not self.enable_profiling:
            yield None
            return
        
        metrics = PerformanceMetrics(operation=operation)
        
        # Capture initial state
        try:
            process = psutil.Process()
            metrics.memory_before_mb = process.memory_info().rss / (1024 * 1024)
        except Exception:
            pass
        
        try:
            yield metrics
        finally:
            # Capture final state
            try:
                process = psutil.Process()
                metrics.memory_after_mb = process.memory_info().rss / (1024 * 1024)
                metrics.cpu_usage_percent = process.cpu_percent()
            except Exception:
                pass
            
            metrics.finalize()
            self.metrics_history.append(metrics)
            
            if operation not in self._metrics_dict:
                self._metrics_dict[operation] = {"count": 0, "total_time": 0.0}
            self._metrics_dict[operation]["count"] += 1
            self._metrics_dict[operation]["total_time"] += (metrics.duration_ms or 0.0) / 1000.0
            
            if metrics.duration_ms and metrics.duration_ms > 1000:  # Log slow operations
                self.logger.warning(
                    f"Slow operation detected: {operation} took {metrics.duration_ms:.2f}ms"
                )
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary."""
        if not self.metrics_history:
            return {"message": "No performance data available"}
        
        operations = defaultdict(list)
        for metric in self.metrics_history:
            operations[metric.operation].append(metric.duration_ms or 0)
        
        summary = {}
        for operation, durations in operations.items():
            if durations:
                summary[operation] = {
                    "count": len(durations),
                    "mean_ms": np.mean(durations),
                    "std_ms": np.std(durations),
                    "min_ms": np.min(durations),
                    "max_ms": np.max(durations),
                    "p95_ms": np.percentile(durations, 95),
                    "p99_ms": np.percentile(durations, 99)
                }
        
        return summary


# Main Service Implementation
class QuantumAudioProcessingService:
    """
    Comprehensive audio processing service with quantum precision,
    pluggable backends, and production-ready architecture.
    """
    
    def __init__(
        self,
        config: Optional[ServiceConfig] = None,
        config_file: Optional[Union[str, Path]] = None
    ):
        """
        Initialize quantum audio processing service.
        
        Args:
            config: Service configuration object
            config_file: Path to configuration file (YAML or TOML)
        """
        # Load configuration
        self.config = self._load_config(config, config_file)
        
        # Setup logging
        self._setup_logging()
        
        # Initialize core components
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.profiler = PerformanceProfiler(self.config.performance.enable_profiling)
        
        # Backend registry
        self.audio_loaders: Dict[str, AudioLoaderProtocol] = {}
        self.spectral_analyzers: Dict[str, SpectralAnalysisProtocol] = {}
        self.bpm_detectors: Dict[str, BPMDetectionProtocol] = {}
        self.embedding_extractors: Dict[str, EmbeddingExtractionProtocol] = {}
        
        # Service state
        self._initialized = False
        self._shutdown = False
        self.executor = ThreadPoolExecutor(max_workers=self.config.performance.max_workers)
        
        # Error healing
        self.error_engine: Optional['ErrorHealingEngine'] = None
        
        # Runtime statistics
        self.processing_stats = defaultdict(int)
        self.start_time = time.time()
        
        self.logger.info(f"Initialized {self.config.service_name} v{self.config.version}")
        self._feature_store = None
    
    @property
    def audio_loader(self) -> Optional[AudioLoaderProtocol]:
        """Expose default audio loader."""
        return self.audio_loaders.get("librosa")
        
    @property
    def spectral_analyzer(self) -> Optional[SpectralAnalysisProtocol]:
        """Expose default spectral analyzer."""
        return self.spectral_analyzers.get("quantum")
        
    @property
    def bpm_detector(self) -> Optional[BPMDetectionProtocol]:
        """Expose default BPM detector."""
        return self.bpm_detectors.get("quantum")
        
    @property
    def embedding_extractor(self) -> Optional[EmbeddingExtractionProtocol]:
        """Expose default embedding extractor."""
        return self.embedding_extractors.get("quantum")
        
    @property
    def error_healing_engine(self) -> Optional['ErrorHealingEngine']:
        """Expose error healing engine."""
        return self.error_engine

    @property
    def feature_store(self) -> Any:
        """Expose default feature store."""
        if self._feature_store is None:
            from quantum_feature_store import QuantumFeatureStore, SQLiteFeatureStorage, FAISSVectorIndex
            db_path = self.config.embedding.model_path.parent / "features.db" if self.config.embedding.model_path else Path("features.db")
            idx_path = self.config.embedding.model_path.parent / "features.index" if self.config.embedding.model_path else Path("features.index")
            storage = SQLiteFeatureStorage(db_path)
            vector_index = FAISSVectorIndex(dimension=512, index_path=idx_path)
            self._feature_store = QuantumFeatureStore(storage, vector_index)
        return self._feature_store

    async def cleanup(self) -> None:
        """Alias for shutdown for backward compatibility with test suite."""
        await self.shutdown()

    async def health_check(self) -> Dict[str, Any]:
        """Alias for get_health_check for backward compatibility."""
        return await self.get_health_check()
        
    async def get_status(self) -> Dict[str, Any]:
        """Alias for get_service_status for backward compatibility."""
        return await self.get_service_status()
    
    def _load_config(
        self, 
        config: Optional[ServiceConfig], 
        config_file: Optional[Union[str, Path]]
    ) -> ServiceConfig:
        """Load configuration from object or file."""
        if config is not None:
            return config
        
        if config_file is not None:
            config_path = Path(config_file)
            if not config_path.exists():
                raise FileNotFoundError(f"Configuration file not found: {config_path}")
            
            with open(config_path, 'r') as f:
                if config_path.suffix.lower() in ['.yaml', '.yml']:
                    config_data = yaml.safe_load(f)
                elif config_path.suffix.lower() == '.toml':
                    config_data = tomli.load(f.buffer)  # type: ignore
                else:
                    config_data = json.load(f)
            
            return ServiceConfig(**config_data)
        
        # Default configuration
        return ServiceConfig()
    
    def _setup_logging(self) -> None:
        """Setup logging configuration."""
        logging.basicConfig(
            level=getattr(logging, self.config.log_level),
            format=self.config.log_format
        )
        
        # Suppress verbose libraries if not in debug mode
        if not self.config.debug:
            logging.getLogger('librosa').setLevel(logging.WARNING)
            logging.getLogger('numba').setLevel(logging.WARNING)
            logging.getLogger('soundfile').setLevel(logging.WARNING)
    
    async def initialize(self) -> None:
        """Initialize service and all backends."""
        if self._initialized:
            return
        
        self.logger.info("Initializing quantum audio processing service...")
        
        try:
            # Initialize error healing engine
            if not self.error_engine:
                from error_healing_framework import ErrorHealingEngine
                self.error_engine = ErrorHealingEngine()
            
            # Register default backends
            await self._register_default_backends()
            
            # Initialize quantum components
            await self._initialize_quantum_components()
            
            # Validate system requirements
            await self._validate_system_requirements()
            
            self._initialized = True
            self.logger.info("Service initialization completed successfully")
            
        except Exception as e:
            self.logger.error(f"Service initialization failed: {str(e)}")
            raise
    
    async def _register_default_backends(self) -> None:
        """Register default backend implementations."""
        # Audio loaders
        self.register_audio_loader("librosa", LibrosaAudioLoader())
        self.register_audio_loader("soundfile", SoundFileAudioLoader())
        
        # Quantum components will be registered in _initialize_quantum_components
        
        self.logger.debug("Default backends registered")
    
    async def _initialize_quantum_components(self) -> None:
        """Initialize quantum precision components."""
        try:
            # Import quantum components
            from async_audio_analyzers import (QuantumBPMDetector,
                                               QuantumSpectralAnalyzer)
            from embedding_pipeline import QuantumEmbeddingExtractor

            # Initialize spectral analyzer
            spectral_analyzer = QuantumSpectralAnalyzer(
                default_sample_rate=self.config.audio.sample_rate,
                default_n_fft=self.config.spectral.n_fft,
                default_hop_length=self.config.spectral.hop_length,
                cache_size=500,
                max_workers=self.config.performance.max_workers,
                enable_caching=True
            )
            self.register_spectral_analyzer("quantum", spectral_analyzer)
            
            # Initialize BPM detector
            bpm_detector = QuantumBPMDetector(
                default_sample_rate=self.config.audio.sample_rate,
                cache_size=500,
                max_workers=self.config.performance.max_workers,
                enable_caching=True
            )
            self.register_bmp_detector("quantum", bpm_detector)
            
            # Initialize embedding extractor
            embedding_extractor = QuantumEmbeddingExtractor(
                model_path=self.config.embedding.model_path,
                scaler_path=self.config.embedding.scaler_path,
                pca_path=self.config.embedding.pca_path,
                cache_size=self.config.embedding.cache_size,
                max_workers=self.config.performance.max_workers,
                enable_caching=self.config.embedding.enable_caching,
                normalization_tolerance=self.config.embedding.normalization_tolerance
            )
            
            await embedding_extractor.initialize()
            self.register_embedding_extractor("quantum", embedding_extractor)
            
            self.logger.debug("Quantum components initialized")
            
        except ImportError as e:
            self.logger.error(f"Failed to import quantum components: {str(e)}")
            raise
        except Exception as e:
            self.logger.error(f"Failed to initialize quantum components: {str(e)}")
            raise
    
    async def _validate_system_requirements(self) -> None:
        """Validate system meets requirements."""
        # Check memory
        available_memory_mb = psutil.virtual_memory().available / (1024 * 1024)
        if self.config.performance.memory_limit_mb:
            if available_memory_mb < self.config.performance.memory_limit_mb:
                self.logger.warning(
                    f"Available memory ({available_memory_mb:.0f}MB) below limit "
                    f"({self.config.performance.memory_limit_mb}MB)"
                )
        
        # Check CPU cores
        cpu_count = psutil.cpu_count()
        if self.config.performance.max_workers > cpu_count:
            self.logger.warning(
                f"Max workers ({self.config.performance.max_workers}) exceeds "
                f"CPU cores ({cpu_count})"
            )
        
        self.logger.debug("System requirements validated")
    
    # Backend registration methods
    def register_audio_loader(self, name: str, loader: AudioLoaderProtocol) -> None:
        """Register an audio loader backend."""
        if not isinstance(loader, AudioLoaderProtocol):
            raise TypeError(f"Loader must implement AudioLoaderProtocol")
        
        self.audio_loaders[name] = loader
        self.logger.debug(f"Registered audio loader: {name}")
    
    def register_spectral_analyzer(self, name: str, analyzer: SpectralAnalysisProtocol) -> None:
        """Register a spectral analysis backend."""
        if not isinstance(analyzer, SpectralAnalysisProtocol):
            raise TypeError(f"Analyzer must implement SpectralAnalysisProtocol")
        
        self.spectral_analyzers[name] = analyzer
        self.logger.debug(f"Registered spectral analyzer: {name}")
    
    def register_bmp_detector(self, name: str, detector: BPMDetectionProtocol) -> None:
        """Register a BPM detection backend."""
        if not isinstance(detector, BPMDetectionProtocol):
            raise TypeError(f"Detector must implement BPMDetectionProtocol")
        
        self.bpm_detectors[name] = detector
        self.logger.debug(f"Registered BPM detector: {name}")
    
    def register_embedding_extractor(self, name: str, extractor: EmbeddingExtractionProtocol) -> None:
        """Register an embedding extraction backend."""
        if not isinstance(extractor, EmbeddingExtractionProtocol):
            raise TypeError(f"Extractor must implement EmbeddingExtractionProtocol")
        
        self.embedding_extractors[name] = extractor
        self.logger.debug(f"Registered embedding extractor: {name}")
    
    # Core processing methods
    async def load_audio(
        self,
        file_path: Union[str, Path],
        loader_name: str = "librosa",
        validate_file: bool = True,
        **kwargs
    ) -> Tuple[AudioSignal, int]:
        """
        Load audio file with specified backend.
        
        Args:
            file_path: Path to audio file
            loader_name: Name of audio loader backend
            validate_file: Whether to validate file before loading
            **kwargs: Additional arguments for loader
            
        Returns:
            Tuple of (audio_signal, sample_rate)
        """
        async with self.profiler.profile_operation("load_audio") as metrics:
            try:
                # Validate service state
                if not self._initialized:
                    raise RuntimeError("Service not initialized")
                
                # Get loader
                if loader_name not in self.audio_loaders:
                    available = list(self.audio_loaders.keys())
                    raise ValueError(f"Unknown audio loader '{loader_name}'. Available: {available}")
                
                loader = self.audio_loaders[loader_name]
                
                # Validate file path
                file_path = Path(file_path)
                if not file_path.exists():
                    raise FileNotFoundError(f"Audio file not found: {file_path}")
                
                # Check file extension
                if file_path.suffix.lower().lstrip('.') not in self.config.audio.supported_formats:
                    raise ValueError(f"Unsupported audio format: {file_path.suffix}")
                
                # Validate file if requested
                if validate_file:
                    is_valid = await loader.validate_audio_file(file_path)
                    if not is_valid:
                        raise ValueError(f"Invalid audio file: {file_path}")
                
                # Load audio
                audio, sample_rate = await loader.load_audio(
                    file_path,
                    target_sr=self.config.audio.sample_rate,
                    mono=self.config.audio.mono_conversion,
                    **kwargs
                )
                
                # Apply audio processing
                audio = await self._process_loaded_audio(audio, sample_rate)
                
                # Update statistics
                self.processing_stats['audio_loaded'] += 1
                
                if metrics:
                    metrics.cache_hit = False
                
                self.logger.debug(
                    f"Loaded audio: {file_path.name}, "
                    f"duration={len(audio)/sample_rate:.2f}s, "
                    f"sr={sample_rate}Hz"
                )
                
                return audio, sample_rate
                
            except Exception as e:
                if metrics:
                    metrics.error_occurred = True
                
                self.logger.error(f"Failed to load audio {file_path}: {str(e)}")
                raise
    
    async def _process_loaded_audio(self, audio: AudioSignal, sample_rate: int) -> AudioSignal:
        """Apply post-loading audio processing."""
        # Validate duration
        duration = len(audio) / sample_rate
        if duration < self.config.audio.min_duration:
            raise ValueError(f"Audio too short: {duration:.3f}s < {self.config.audio.min_duration}s")
        if duration > self.config.audio.max_duration:
            raise ValueError(f"Audio too long: {duration:.1f}s > {self.config.audio.max_duration}s")
        
        # Normalize audio if requested
        if self.config.audio.normalize_audio:
            max_val = np.max(np.abs(audio))
            if max_val > EPSILON_TOLERANCE:
                audio = audio / max_val
        
        # Remove silence if requested
        if self.config.audio.remove_silence:
            # Simple silence removal (can be enhanced)
            non_silent = np.abs(audio) > 0.01 * np.max(np.abs(audio))
            if np.any(non_silent):
                start_idx = np.argmax(non_silent)
                end_idx = len(audio) - np.argmax(non_silent[::-1])
                audio = audio[start_idx:end_idx]
        
        return audio
    
    async def analyze_spectrum(
        self,
        audio: AudioSignal,
        sample_rate: int,
        analyzer_name: str = "quantum",
        **kwargs
    ) -> 'SpectralFeatures':
        """
        Perform spectral analysis with specified backend.
        
        Args:
            audio: Audio signal
            sample_rate: Sample rate
            analyzer_name: Name of spectral analysis backend
            **kwargs: Additional arguments for analyzer
            
        Returns:
            SpectralFeatures object
        """
        async with self.profiler.profile_operation("analyze_spectrum") as metrics:
            try:
                # Get analyzer
                if analyzer_name not in self.spectral_analyzers:
                    available = list(self.spectral_analyzers.keys())
                    raise ValueError(f"Unknown spectral analyzer '{analyzer_name}'. Available: {available}")
                
                analyzer = self.spectral_analyzers[analyzer_name]
                
                # Perform analysis
                features = await analyzer.analyze_spectrum(
                    audio=audio,
                    sample_rate=sample_rate,
                    n_fft=self.config.spectral.n_fft,
                    hop_length=self.config.spectral.hop_length,
                    window=self.config.spectral.window,
                    compute_phase=self.config.spectral.compute_phase,
                    extract_features=self.config.spectral.extract_features,
                    **kwargs
                )
                
                # Update statistics
                self.processing_stats['spectrum_analyzed'] += 1
                
                if metrics:
                    metrics.cache_hit = hasattr(features, 'computation_time_ms') and features.computation_time_ms == 0
                
                return features
                
            except Exception as e:
                if metrics:
                    metrics.error_occurred = True
                
                self.logger.error(f"Spectral analysis failed: {str(e)}")
                raise
    
    async def detect_bpm(
        self,
        audio: AudioSignal,
        sample_rate: int,
        detector_name: str = "quantum",
        **kwargs
    ) -> 'BPMResult':
        """
        Detect BPM with specified backend.
        
        Args:
            audio: Audio signal
            sample_rate: Sample rate
            detector_name: Name of BPM detection backend
            **kwargs: Additional arguments for detector
            
        Returns:
            BPMResult object
        """
        async with self.profiler.profile_operation("detect_bpm") as metrics:
            try:
                # Get detector
                if detector_name not in self.bpm_detectors:
                    available = list(self.bpm_detectors.keys())
                    raise ValueError(f"Unknown BPM detector '{detector_name}'. Available: {available}")
                
                detector = self.bpm_detectors[detector_name]
                
                # Perform detection
                result = await detector.detect_bpm(
                    audio=audio,
                    sample_rate=sample_rate,
                    method=self.config.bpm.method,
                    tempo_prior=self.config.bpm.tempo_prior,
                    max_tempo=self.config.bpm.max_tempo,
                    aggregate_beat_times=self.config.bpm.aggregate_beat_times,
                    **kwargs
                )
                
                # Validate confidence threshold
                if result.confidence < self.config.bpm.confidence_threshold:
                    self.logger.warning(
                        f"BPM detection confidence ({result.confidence:.3f}) below threshold "
                        f"({self.config.bpm.confidence_threshold:.3f})"
                    )
                
                # Update statistics
                self.processing_stats['bpm_detected'] += 1
                
                if metrics:
                    metrics.cache_hit = hasattr(result, 'computation_time_ms') and result.computation_time_ms == 0
                
                return result
                
            except Exception as e:
                if metrics:
                    metrics.error_occurred = True
                
                self.logger.error(f"BPM detection failed: {str(e)}")
                raise
    
    async def extract_embeddings(
        self,
        audio_features: FloatArray,
        extractor_name: str = "quantum",
        **kwargs
    ) -> Tuple[FloatArray, 'ProcessingMetrics']:
        """
        Extract embeddings with specified backend.
        
        Args:
            audio_features: Input audio features
            extractor_name: Name of embedding extraction backend
            **kwargs: Additional arguments for extractor
            
        Returns:
            Tuple of (embedding_vector, processing_metrics)
        """
        async with self.profiler.profile_operation("extract_embeddings") as metrics:
            try:
                # Get extractor
                if extractor_name not in self.embedding_extractors:
                    available = list(self.embedding_extractors.keys())
                    raise ValueError(f"Unknown embedding extractor '{extractor_name}'. Available: {available}")
                
                extractor = self.embedding_extractors[extractor_name]
                
                # Extract embeddings
                embeddings, processing_metrics = await extractor.extract_embeddings(
                    audio_features=audio_features,
                    normalize=self.config.embedding.normalize,
                    **kwargs
                )
                
                # Update statistics
                self.processing_stats['embeddings_extracted'] += 1
                
                if metrics:
                    metrics.cache_hit = processing_metrics.cache_hit
                
                return embeddings, processing_metrics
                
            except Exception as e:
                if metrics:
                    metrics.error_occurred = True
                
                self.logger.error(f"Embedding extraction failed: {str(e)}")
                raise
    
    async def process_audio_file(
        self,
        file_path: Union[str, Path],
        include_spectral: bool = True,
        include_bpm: bool = True,
        include_embeddings: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Comprehensive audio file processing.
        
        Args:
            file_path: Path to audio file
            include_spectral: Whether to include spectral analysis
            include_bpm: Whether to include BPM detection
            include_embeddings: Whether to include embedding extraction
            **kwargs: Additional processing arguments
            
        Returns:
            Dictionary with all processing results
        """
        async with self.profiler.profile_operation("process_audio_file") as metrics:
            start_time = time.time()
            
            try:
                self.logger.info(f"Processing audio file: {file_path}")
                
                # Load audio
                audio, sample_rate = await self.load_audio(file_path, **kwargs)
                
                results = {
                    'file_path': str(file_path),
                    'audio_info': {
                        'duration_seconds': len(audio) / sample_rate,
                        'sample_rate': sample_rate,
                        'samples': len(audio),
                        'channels': 1  # We convert to mono
                    },
                    'processing_time_ms': None,
                    'success': True,
                    'errors': []
                }
                
                # Spectral analysis
                if include_spectral:
                    try:
                        spectral_features = await self.analyze_spectrum(audio, sample_rate)
                        results['spectral_features'] = spectral_features.to_dict()
                    except Exception as e:
                        error_msg = f"Spectral analysis failed: {str(e)}"
                        self.logger.error(error_msg)
                        results['errors'].append(error_msg)
                        results['spectral_features'] = None
                
                # BPM detection
                if include_bpm:
                    try:
                        bpm_result = await self.detect_bpm(audio, sample_rate)
                        results['bpm_result'] = bpm_result.to_dict()
                    except Exception as e:
                        error_msg = f"BPM detection failed: {str(e)}"
                        self.logger.error(error_msg)
                        results['errors'].append(error_msg)
                        results['bpm_result'] = None
                
                # Embedding extraction
                if include_embeddings:
                    try:
                        # Pass raw audio waveform and sample_rate directly to extract_embeddings
                        embeddings, emb_metrics = await self.extract_embeddings(
                            audio,
                            sampling_rate=sample_rate
                        )
                        
                        results['embeddings'] = {
                            'vector': embeddings.tolist(),
                            'dimension': len(embeddings),
                            'metrics': emb_metrics.to_dict()
                        }
                    except Exception as e:
                        error_msg = f"Embedding extraction failed: {str(e)}"
                        self.logger.error(error_msg)
                        results['errors'].append(error_msg)
                        results['embeddings'] = None
                
                # Finalize results
                results['processing_time_ms'] = (time.time() - start_time) * 1000
                results['success'] = len(results['errors']) == 0
                
                # Expose aliases and compatibility fields for tests
                results['spectral_result'] = results.get('spectral_features')
                results['processing_metrics'] = {
                    'total_duration': results['processing_time_ms'],
                    'success': results['success']
                }
                if results['errors']:
                    results['error'] = results['errors'][0]
                
                # Update statistics
                self.processing_stats['files_processed'] += 1
                if not results['success']:
                    self.processing_stats['processing_errors'] += 1
                
                if metrics:
                    metrics.error_occurred = not results['success']
                
                self.logger.info(
                    f"Audio processing completed: {file_path} "
                    f"(success={results['success']}, "
                    f"time={results['processing_time_ms']:.2f}ms)"
                )
                
                return results
                
            except Exception as e:
                if metrics:
                    metrics.error_occurred = True
                
                error_msg = f"Audio file processing failed: {str(e)}"
                self.logger.error(error_msg)
                
                return {
                    'file_path': str(file_path),
                    'success': False,
                    'errors': [error_msg],
                    'error': error_msg,
                    'processing_time_ms': (time.time() - start_time) * 1000
                }
    
    # Service management methods
    async def get_service_status(self) -> Dict[str, Any]:
        """Get comprehensive service status."""
        current_time = time.time()
        uptime_seconds = current_time - self.start_time
        
        # Get system metrics
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            
            system_metrics = {
                'memory_usage_mb': memory_info.rss / (1024 * 1024),
                'memory_percent': process.memory_percent(),
                'cpu_percent': process.cpu_percent(),
                'num_threads': process.num_threads(),
                'system_memory_available_mb': psutil.virtual_memory().available / (1024 * 1024),
                'system_cpu_percent': psutil.cpu_percent(interval=1),
                'system_load_average': psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
            }
        except Exception:
            system_metrics = {}
        
        return {
            'service_name': self.config.service_name,
            'version': self.config.version,
            'uptime': uptime_seconds,
            'performance_metrics': self.profiler.get_performance_summary(),
            'component_status': {
                'audio_loaders': list(self.audio_loaders.keys()),
                'spectral_analyzers': list(self.spectral_analyzers.keys()),
                'bpm_detectors': list(self.bpm_detectors.keys()),
                'embedding_extractors': list(self.embedding_extractors.keys())
            },
            'service_info': {
                'name': self.config.service_name,
                'version': self.config.version,
                'uptime_seconds': uptime_seconds,
                'initialized': self._initialized,
                'shutdown': self._shutdown
            },
            'processing_statistics': dict(self.processing_stats),
            'registered_backends': {
                'audio_loaders': list(self.audio_loaders.keys()),
                'spectral_analyzers': list(self.spectral_analyzers.keys()),
                'bpm_detectors': list(self.bpm_detectors.keys()),
                'embedding_extractors': list(self.embedding_extractors.keys())
            },
            'configuration': self.config.model_dump(),
            'system_metrics': system_metrics,
            'performance_summary': self.profiler.get_performance_summary()
        }
    
    async def get_health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check."""
        health_status = {
            'status': 'healthy',
            'checks': {},
            'timestamp': time.time(),
            'uptime': time.time() - self.start_time,
            'version': self.config.version,
            'components': {}
        }
        
        try:
            # Check initialization
            health_status['checks']['initialization'] = {
                'status': 'pass' if self._initialized else 'fail',
                'message': 'Service initialized' if self._initialized else 'Service not initialized'
            }
            
            # Check backends
            backend_checks = {
                'audio_loaders': len(self.audio_loaders) > 0,
                'spectral_analyzers': len(self.spectral_analyzers) > 0,
                'bpm_detectors': len(self.bpm_detectors) > 0,
                'embedding_extractors': len(self.embedding_extractors) > 0
            }
            
            for backend_type, has_backends in backend_checks.items():
                health_status['checks'][backend_type] = {
                    'status': 'pass' if has_backends else 'warn',
                    'message': f"Backends available" if has_backends else f"No backends registered"
                }
            
            # Populate components for test compatibility
            health_status['components'] = {
                'audio_loader': 'healthy' if len(self.audio_loaders) > 0 else 'unhealthy',
                'spectral_analyzer': 'healthy' if len(self.spectral_analyzers) > 0 else 'unhealthy',
                'bpm_detector': 'healthy' if len(self.bpm_detectors) > 0 else 'unhealthy',
                'embedding_extractor': 'healthy' if len(self.embedding_extractors) > 0 else 'unhealthy'
            }
            
            # Check memory usage
            try:
                process = psutil.Process()
                memory_percent = process.memory_percent()
                
                health_status['checks']['memory'] = {
                    'status': 'pass' if memory_percent < 80 else 'warn' if memory_percent < 95 else 'fail',
                    'message': f"Memory usage: {memory_percent:.1f}%",
                    'value': memory_percent
                }
            except Exception:
                health_status['checks']['memory'] = {
                    'status': 'unknown',
                    'message': 'Could not check memory usage'
                }
            
            # Overall status
            failed_checks = [
                check for check in health_status['checks'].values() 
                if check['status'] == 'fail'
            ]
            
            if failed_checks:
                health_status['status'] = 'unhealthy'
            elif any(check['status'] == 'warn' for check in health_status['checks'].values()):
                health_status['status'] = 'degraded'
            
        except Exception as e:
            health_status['status'] = 'unhealthy'
            health_status['error'] = str(e)
        
        return health_status
    
    async def shutdown(self) -> None:
        """Graceful service shutdown."""
        if self._shutdown:
            return
        
        self.logger.info("Shutting down quantum audio processing service...")
        
        try:
            # Mark as shutting down
            self._shutdown = True
            
            # Shutdown error healing engine
            if self.error_engine:
                await self.error_engine.shutdown()
            
            # Shutdown quantum components
            for extractor in self.embedding_extractors.values():
                if hasattr(extractor, 'cleanup'):
                    await extractor.cleanup()
            
            for detector in self.bpm_detectors.values():
                if hasattr(detector, 'cleanup'):
                    await detector.cleanup()
            
            # Shutdown thread pool
            if self.executor:
                self.executor.shutdown(wait=True)
            
            self.logger.info("Service shutdown completed")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {str(e)}")
            raise


# Example usage and testing
async def main():
    """Example usage of the quantum audio processing service."""
    
    # Create service with custom configuration
    config = ServiceConfig(
        audio=AudioConfig(
            sample_rate=22050,
            normalize_audio=True,
            remove_silence=True
        ),
        performance=PerformanceConfig(
            max_workers=2,
            processing_mode=ProcessingMode.BALANCED,
            enable_profiling=True
        ),
        debug=True
    )
    
    service = QuantumAudioProcessingService(config=config)
    
    try:
        # Initialize service
        await service.initialize()
        
        # Check health
        health = await service.get_health_check()
        print(f"Service health: {health['status']}")
        
        # Get service status
        status = await service.get_service_status()
        print(f"Service uptime: {status['service_info']['uptime_seconds']:.2f}s")
        print(f"Registered backends: {status['registered_backends']}")
        
        # Example audio processing (would work with real audio file)
        # results = await service.process_audio_file("example.wav")
        # print(f"Processing results: {results['success']}")
        
    except Exception as e:
        print(f"Service error: {str(e)}")
    
    finally:
        await service.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
