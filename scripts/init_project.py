#!/usr/bin/env python3
"""
🚀 QUANTUM AUDIO PROJECT INITIALIZER
====================================

MAXIMUM RECURSION POWERS ACTIVATED!

Creates complete project structure with:
- Recursive directory creation
- Automatic __init__.py generation
- Template-based file creation
- Test structure generation
- Force overwrite capabilities
"""

import os
import argparse
from pathlib import Path

# Configuration
BASE_DIR = Path(__file__).resolve().parent.parent / "src"
TESTS_DIR = Path(__file__).resolve().parent.parent / "tests"

# Module structure with depth tracking
MODULES = [
    "core/config",
    "core/types", 
    "core/exceptions",
    "core/utils",
    "audio/loaders",
    "audio/processors", 
    "audio/validators",
    "analysis/spectral",
    "analysis/bpm",
    "analysis/embeddings",
    "error_healing",
    "storage",
    "api/routes",
    "api/middleware", 
    "api/schemas",
    "monitoring"
]

# Template configurations
TEMPLATES = {
    "fastapi": {
        "name": "FastAPI Service",
        "files": {
            "api/main.py": '''\
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.core.config.settings import Settings

app = FastAPI(title="Quantum Audio API", version="2.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "quantum-audio"}
''',
            "api/routes/audio.py": '''\
from fastapi import APIRouter, UploadFile, File, HTTPException
from src.audio.service import AudioService

router = APIRouter(prefix="/audio", tags=["audio"])

@router.post("/process")
async def process_audio(file: UploadFile = File(...)):
    try:
        service = AudioService()
        result = await service.process_file(file)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
'''
        }
    },
    "cli": {
        "name": "CLI Application", 
        "files": {
            "cli/main.py": '''\
import click
import asyncio
from pathlib import Path
from src.audio.service import AudioService

@click.group()
def cli():
    """Quantum Audio CLI"""
    pass

@cli.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--output', '-o', help='Output file path')
async def process(file_path, output):
    """Process audio file"""
    service = AudioService()
    result = await service.process_file(Path(file_path))
    click.echo(f"Processing complete: {result}")

if __name__ == '__main__':
    cli()
'''
        }
    },
    "worker": {
        "name": "Background Worker",
        "files": {
            "worker/main.py": '''\
import asyncio
import logging
from src.audio.service import AudioService
from src.storage.queue import AudioQueue

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def process_queue():
    """Process audio files from queue"""
    service = AudioService()
    queue = AudioQueue()
    
    while True:
        try:
            task = await queue.get_next()
            if task:
                result = await service.process_file(task.file_path)
                await queue.mark_complete(task.id, result)
            else:
                await asyncio.sleep(1)
        except Exception as e:
            logger.error(f"Processing error: {e}")

if __name__ == "__main__":
    asyncio.run(process_queue())
'''
        }
    }
}

# Core example files
EXAMPLE_CODE = {
    "core/config/settings.py": '''\
from pydantic import BaseSettings, Field
from typing import Set
from enum import Enum

class ProcessingMode(Enum):
    FAST = "fast"
    BALANCED = "balanced" 
    QUALITY = "quality"
    PRECISION = "precision"

class AudioSettings(BaseSettings):
    sample_rate: int = Field(default=22050, ge=8000, le=192000)
    max_duration: float = Field(default=600.0, gt=0, le=3600)
    normalize_audio: bool = True
    supported_formats: Set[str] = {"wav", "mp3", "flac", "ogg"}
    
    class Config:
        env_prefix = 'AUDIO_'

class Settings(BaseSettings):
    audio: AudioSettings = AudioSettings()
    service_name: str = "quantum-audio-service"
    version: str = "2.0.0"
    debug: bool = False
    
    class Config:
        env_file = ".env"
''',
    
    "core/types/audio.py": '''\
from typing import Protocol, Union, Tuple, Optional
from pathlib import Path
import numpy as np
import numpy.typing as npt

AudioSignal = npt.NDArray[np.floating]
SampleRate = int
Duration = float

class AudioLoader(Protocol):
    """Protocol for audio loading backends."""
    
    async def load(
        self, 
        file_path: Union[str, Path], 
        target_sr: int = 22050,
        mono: bool = True
    ) -> Tuple[AudioSignal, SampleRate]:
        """Load audio file and return signal with sample rate."""
        ...
    
    async def validate(
        self, file_path: Union[str, Path]
    ) -> bool:
        """Validate if file is a valid audio file."""
        ...

class AudioProcessor(Protocol):
    """Protocol for audio processing operations."""
    
    async def process(
        self, 
        audio: AudioSignal, 
        sample_rate: SampleRate,
        **kwargs
    ) -> AudioSignal:
        """Process audio signal."""
        ...

class SpectralAnalyzer(Protocol):
    """Protocol for spectral analysis."""
    
    async def analyze(
        self,
        audio: AudioSignal,
        sample_rate: SampleRate,
        **kwargs
    ) -> 'SpectralFeatures':
        """Perform spectral analysis."""
        ...
''',
    
    "core/exceptions/base.py": '''\
from typing import Optional, Dict, Any
import time
from enum import Enum

class ErrorSeverity(Enum):
    TRACE = "trace"
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    FATAL = "fatal"

class ErrorCategory(Enum):
    VALIDATION_ERROR = "validation_error"
    COMPUTATION_ERROR = "computation_error"
    NUMERICAL_INSTABILITY = "numerical_instability"
    QUANTUM_PRECISION_ERROR = "quantum_precision_error"
    MEMORY_ERROR = "memory_error"
    TIMEOUT_ERROR = "timeout_error"
    FILE_IO_ERROR = "file_io_error"
    UNKNOWN_ERROR = "unknown_error"

class QuantumAudioError(Exception):
    """Base exception for quantum audio processing errors."""
    
    def __init__(
        self, 
        message: str, 
        error_code: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        category: ErrorCategory = ErrorCategory.UNKNOWN_ERROR,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.error_code = error_code
        self.severity = severity
        self.category = category
        self.details = details or {}
        self.timestamp = time.time()
''',
    
    "audio/loaders/librosa_loader.py": '''\
import asyncio
import logging
import warnings
from pathlib import Path
from typing import Union, Tuple
import numpy as np
import librosa
from anyio import to_thread

from src.core.types.audio import AudioSignal, SampleRate
from src.core.exceptions.audio import AudioValidationError, AudioProcessingError

class LibrosaLoader:
    """Librosa-based audio loader implementation."""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    async def load(
        self, 
        file_path: Union[str, Path], 
        target_sr: int = 22050,
        mono: bool = True
    ) -> Tuple[AudioSignal, SampleRate]:
        """Load audio using librosa with async wrapper."""
        
        def _load_sync() -> Tuple[AudioSignal, SampleRate]:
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
                    raise AudioProcessingError("Loaded audio contains non-finite values")
                
                return audio, sr
        
        try:
            audio, sample_rate = await to_thread.run_sync(_load_sync)
            await self._validate_audio_signal(audio)
            
            self.logger.debug(
                f"Loaded audio: {Path(file_path).name}, "
                f"duration={len(audio)/sample_rate:.2f}s, "
                f"sr={sample_rate}Hz"
            )
            
            return audio, sample_rate
            
        except Exception as e:
            self.logger.error(f"Failed to load audio {file_path}: {str(e)}")
            raise AudioProcessingError(f"Audio loading failed: {str(e)}")
    
    async def validate(self, file_path: Union[str, Path]) -> bool:
        """Validate audio file using librosa."""
        try:
            def _validate_sync() -> bool:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    duration = librosa.get_duration(path=str(file_path))
                    return duration > 0
            
            return await to_thread.run_sync(_validate_sync)
        except Exception:
            return False
    
    async def _validate_audio_signal(self, audio: AudioSignal) -> None:
        """Validate loaded audio signal."""
        if not isinstance(audio, np.ndarray):
            raise AudioValidationError("Audio signal must be numpy array")
        
        if not np.all(np.isfinite(audio)):
            raise AudioValidationError("Audio signal contains non-finite values")
        
        if len(audio) == 0:
            raise AudioValidationError("Audio signal is empty")
''',
    
    "analysis/spectral/analyzer.py": '''\
import librosa
import numpy as np
import time
from typing import Optional
from anyio import to_thread
from src.core.types.audio import AudioSignal, SampleRate
from src.core.exceptions.audio import AudioProcessingError

class SpectralAnalyzer:
    """Quantum-precision spectral analyzer with async processing."""
    
    def __init__(
        self,
        default_sample_rate: int = 22050,
        default_n_fft: int = 2048,
        default_hop_length: int = 512
    ):
        self.default_sample_rate = default_sample_rate
        self.default_n_fft = default_n_fft
        self.default_hop_length = default_hop_length
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    async def analyze(
        self,
        audio: AudioSignal,
        sample_rate: Optional[SampleRate] = None,
        n_fft: Optional[int] = None,
        hop_length: Optional[int] = None,
        window: str = 'hann',
        compute_phase: bool = False,
        extract_features: bool = True
    ):
        """Perform spectral analysis with async wrapper."""
        
        sample_rate = sample_rate or self.default_sample_rate
        n_fft = n_fft or self.default_n_fft
        hop_length = hop_length or self.default_hop_length
        
        start_time = time.time()
        
        def _analyze_sync():
            # STFT computation
            stft = librosa.stft(
                audio,
                n_fft=n_fft,
                hop_length=hop_length,
                window=window
            )
            
            # Magnitude and phase
            magnitudes = np.abs(stft)
            frequencies = librosa.fft_frequencies(sr=sample_rate, n_fft=n_fft)
            
            return {
                'frequencies': frequencies,
                'magnitudes': magnitudes,
                'sample_rate': sample_rate,
                'n_fft': n_fft,
                'hop_length': hop_length
            }
        
        try:
            result = await to_thread.run_sync(_analyze_sync)
            result['computation_time_ms'] = (time.time() - start_time) * 1000
            
            self.logger.debug(
                f"Spectral analysis completed: "
                f"freq_range=[{result['frequencies'][0]:.1f}, {result['frequencies'][-1]:.1f}]Hz, "
                f"time={result['computation_time_ms']:.2f}ms"
            )
            
            return result
            
        except Exception as e:
            self.logger.error(f"Spectral analysis failed: {str(e)}")
            raise AudioProcessingError(f"Spectral analysis failed: {str(e)}")
''',
    
    "error_healing/circuit_breaker.py": '''\
from enum import Enum
from typing import Callable, Awaitable, Any, Optional
import time
import logging

class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

class CircuitBreaker:
    """Circuit breaker pattern implementation."""
    
    def __init__(
        self, 
        failure_threshold: int = 5,
        timeout_seconds: float = 60.0,
        expected_exception: type = Exception
    ):
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.expected_exception = expected_exception
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.last_success_time: Optional[float] = None
        
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    def __call__(self, func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        """Decorator to apply circuit breaker to function."""
        
        async def wrapper(*args, **kwargs) -> Any:
            if self.state == CircuitState.OPEN:
                if self._should_attempt_reset():
                    self.state = CircuitState.HALF_OPEN
                    self.logger.info("Circuit breaker transitioning to HALF_OPEN")
                else:
                    raise Exception("Circuit breaker is OPEN")
            
            try:
                result = await func(*args, **kwargs)
                self._on_success()
                return result
            except self.expected_exception as e:
                self._on_failure()
                raise e
        
        return wrapper
    
    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt reset."""
        if self.last_failure_time is None:
            return False
        
        return time.time() - self.last_failure_time >= self.timeout_seconds
    
    def _on_success(self) -> None:
        """Handle successful operation."""
        self.failure_count = 0
        self.last_success_time = time.time()
        
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.CLOSED
            self.logger.info("Circuit breaker reset to CLOSED")
    
    def _on_failure(self) -> None:
        """Handle failed operation."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            self.logger.warning(f"Circuit breaker opened after {self.failure_count} failures")
'''
}

# Test templates
TEST_TEMPLATES = {
    "test_audio_loaders.py": '''\
import pytest
import numpy as np
from pathlib import Path
from src.audio.loaders.librosa_loader import LibrosaLoader

class TestLibrosaLoader:
    @pytest.fixture
    def loader(self):
        return LibrosaLoader()
    
    @pytest.mark.asyncio
    async def test_load_audio(self, loader):
        # Test implementation
        pass
    
    @pytest.mark.asyncio
    async def test_validate_audio(self, loader):
        # Test implementation
        pass
''',
    
    "test_spectral_analyzer.py": '''\
import pytest
import numpy as np
from src.analysis.spectral.analyzer import SpectralAnalyzer

class TestSpectralAnalyzer:
    @pytest.fixture
    def analyzer(self):
        return SpectralAnalyzer()
    
    @pytest.mark.asyncio
    async def test_analyze_spectrum(self, analyzer):
        # Test implementation
        pass
''',
    
    "test_circuit_breaker.py": '''\
import pytest
import asyncio
from src.error_healing.circuit_breaker import CircuitBreaker

class TestCircuitBreaker:
    @pytest.fixture
    def breaker(self):
        return CircuitBreaker(failure_threshold=2, timeout_seconds=1.0)
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_success(self, breaker):
        # Test implementation
        pass
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_failure(self, breaker):
        # Test implementation
        pass
'''
}

def create_module_structure(force: bool = False):
    """Create complete module structure recursively."""
    print("🚀 Creating project structure with MAXIMUM RECURSION...")
    
    for module_path in MODULES:
        abs_path = BASE_DIR / module_path
        if abs_path.exists() and not force:
            print(f"⚠️  Directory exists (skipping): {module_path}")
            continue
        
        abs_path.mkdir(parents=True, exist_ok=True)
        print(f"📁 Created: {module_path}")
    
    print("✅ All module directories created.")

def create_init_files_recursively(base: Path, force: bool = False):
    """Recursively create __init__.py files with depth tracking."""
    print("🧩 Scanning for missing __init__.py files...")
    
    init_count = 0
    for dirpath, dirnames, filenames in os.walk(base):
        init_path = Path(dirpath) / "__init__.py"
        
        if not init_path.exists() or force:
            init_path.touch()
            rel_path = init_path.relative_to(BASE_DIR.parent)
            print(f"🧩 Added __init__.py to: {rel_path}")
            init_count += 1
    
    print(f"✅ Created {init_count} __init__.py files")

def create_example_files(force: bool = False):
    """Create example files with force overwrite option."""
    print("📄 Creating example files...")
    
    for rel_path, content in EXAMPLE_CODE.items():
        abs_path = BASE_DIR / rel_path
        
        if abs_path.exists() and not force:
            print(f"⚠️  File exists (skipping): {rel_path}")
            continue
        
        abs_path.parent.mkdir(parents=True, exist_ok=True)
        with open(abs_path, "w") as f:
            f.write(content)
        print(f"📄 Created: {rel_path}")
    
    print("✅ All example files created.")

def create_template_files(template: str, force: bool = False):
    """Create template-specific files."""
    if template not in TEMPLATES:
        print(f"❌ Unknown template: {template}")
        return
    
    template_config = TEMPLATES[template]
    print(f"🎨 Creating {template_config['name']} template files...")
    
    for rel_path, content in template_config['files'].items():
        abs_path = BASE_DIR.parent / rel_path
        
        if abs_path.exists() and not force:
            print(f"⚠️  File exists (skipping): {rel_path}")
            continue
        
        abs_path.parent.mkdir(parents=True, exist_ok=True)
        with open(abs_path, "w") as f:
            f.write(content)
        print(f"📄 Created: {rel_path}")
    
    print(f"✅ {template_config['name']} template files created.")

def create_test_structure(force: bool = False):
    """Create test directory structure and example tests."""
    print("🧪 Creating test structure...")
    
    # Create test directories
    test_dirs = [
        "unit/test_audio",
        "unit/test_analysis", 
        "unit/test_embeddings",
        "integration/test_api",
        "integration/test_processing",
        "fixtures/audio_samples"
    ]
    
    for test_dir in test_dirs:
        abs_path = TESTS_DIR / test_dir
        abs_path.mkdir(parents=True, exist_ok=True)
        print(f"📁 Created test dir: {test_dir}")
    
    # Create example test files
    for test_file, content in TEST_TEMPLATES.items():
        abs_path = TESTS_DIR / "unit" / test_file
        
        if abs_path.exists() and not force:
            print(f"⚠️  Test file exists (skipping): {test_file}")
            continue
        
        with open(abs_path, "w") as f:
            f.write(content)
        print(f"🧪 Created test file: {test_file}")
    
    # Create __init__.py files for tests
    create_init_files_recursively(TESTS_DIR, force)
    
    print("✅ Test structure created.")

def create_config_files(force: bool = False):
    """Create configuration files."""
    print("⚙️  Creating configuration files...")
    
    config_dir = BASE_DIR.parent / "config"
    config_dir.mkdir(exist_ok=True)
    
    config_files = {
        "development.yaml": '''\
# Development configuration
service:
  name: "quantum-audio-service"
  version: "2.0.0"
  debug: true

audio:
  sample_rate: 22050
  max_duration: 600.0
  normalize_audio: true

processing:
  max_workers: 4
  enable_profiling: true
''',
        "production.yaml": '''\
# Production configuration
service:
  name: "quantum-audio-service"
  version: "2.0.0"
  debug: false

audio:
  sample_rate: 22050
  max_duration: 600.0
  normalize_audio: true

processing:
  max_workers: 8
  enable_profiling: false
''',
        "testing.yaml": '''\
# Testing configuration
service:
  name: "quantum-audio-service-test"
  version: "2.0.0"
  debug: true

audio:
  sample_rate: 22050
  max_duration: 60.0
  normalize_audio: false

processing:
  max_workers: 2
  enable_profiling: false
'''
    }
    
    for filename, content in config_files.items():
        config_path = config_dir / filename
        
        if config_path.exists() and not force:
            print(f"⚠️  Config file exists (skipping): {filename}")
            continue
        
        with open(config_path, "w") as f:
            f.write(content)
        print(f"⚙️  Created config: {filename}")
    
    print("✅ Configuration files created.")

def create_docker_files(force: bool = False):
    """Create Docker configuration files."""
    print("🐳 Creating Docker files...")
    
    docker_dir = BASE_DIR.parent / "docker"
    docker_dir.mkdir(exist_ok=True)
    
    docker_files = {
        "Dockerfile": '''\
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    ffmpeg \\
    libsndfile1 \\
    libfftw3-dev \\
    pkg-config \\
    gcc \\
    g++ \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY src/ ./src/
COPY config/ ./config/

EXPOSE 8000

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
''',
        "docker-compose.yml": '''\
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=production
    depends_on:
      - redis
      - postgres
    volumes:
      - ./data:/app/data
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
  
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: quantum_audio
      POSTGRES_USER: quantum
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  redis_data:
  postgres_data:
'''
    }
    
    for filename, content in docker_files.items():
        docker_path = docker_dir / filename
        
        if docker_path.exists() and not force:
            print(f"⚠️  Docker file exists (skipping): {filename}")
            continue
        
        with open(docker_path, "w") as f:
            f.write(content)
        print(f"🐳 Created Docker file: {filename}")
    
    print("✅ Docker files created.")

def main():
    """Main initialization function with command line arguments."""
    parser = argparse.ArgumentParser(
        description="🚀 Quantum Audio Project Initializer with MAXIMUM RECURSION",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/init_project.py                    # Basic initialization
  python scripts/init_project.py --force           # Force overwrite existing files
  python scripts/init_project.py --template fastapi # Create FastAPI template
  python scripts/init_project.py --template cli    # Create CLI template
  python scripts/init_project.py --template worker # Create worker template
        """
    )
    
    parser.add_argument(
        "--force", 
        action="store_true",
        help="Force overwrite existing files"
    )
    
    parser.add_argument(
        "--template",
        choices=list(TEMPLATES.keys()),
        help="Create additional template files (fastapi, cli, worker)"
    )
    
    parser.add_argument(
        "--no-tests",
        action="store_true", 
        help="Skip test structure creation"
    )
    
    parser.add_argument(
        "--no-config",
        action="store_true",
        help="Skip configuration files creation"
    )
    
    parser.add_argument(
        "--no-docker",
        action="store_true",
        help="Skip Docker files creation"
    )
    
    args = parser.parse_args()
    
    print("🌟 QUANTUM AUDIO PROJECT INITIALIZER")
    print("=" * 50)
    
    # Create base structure
    create_module_structure(args.force)
    create_init_files_recursively(BASE_DIR, args.force)
    create_example_files(args.force)
    
    # Create template files if specified
    if args.template:
        create_template_files(args.template, args.force)
    
    # Create test structure unless disabled
    if not args.no_tests:
        create_test_structure(args.force)
    
    # Create config files unless disabled
    if not args.no_config:
        create_config_files(args.force)
    
    # Create Docker files unless disabled
    if not args.no_docker:
        create_docker_files(args.force)
    
    print("\n🏁 PROJECT INITIALIZATION COMPLETE!")
    print("=" * 50)
    print("📁 Project structure created successfully")
    print("🧩 All __init__.py files generated")
    print("📄 Example files created")
    
    if args.template:
        print(f"🎨 {TEMPLATES[args.template]['name']} template applied")
    
    if not args.no_tests:
        print("🧪 Test structure created")
    
    if not args.no_config:
        print("⚙️  Configuration files created")
    
    if not args.no_docker:
        print("🐳 Docker files created")
    
    print("\n🚀 Ready to start development!")
    print("💡 Next steps:")
    print("   1. Install dependencies: pip install -r requirements.txt")
    print("   2. Run tests: pytest tests/")
    print("   3. Start development server: uvicorn src.api.main:app --reload")

if __name__ == "__main__":
    main() 