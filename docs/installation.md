# Installation Guide

This guide provides comprehensive instructions for installing the Quantum Audio Processing System on various platforms and environments.

## 📋 Prerequisites

### System Requirements

- **Python**: 3.8 or higher
- **Memory**: Minimum 4GB RAM, recommended 8GB+ for production
- **Storage**: At least 2GB free space for dependencies and models
- **CPU**: Multi-core processor recommended for optimal performance

### Operating System Support

- **Linux**: Ubuntu 18.04+, CentOS 7+, Debian 9+
- **macOS**: 10.14+ (Mojave or later)
- **Windows**: 10+ (with WSL2 recommended)

## 🚀 Quick Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd quantum-audio-processing
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/macOS:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

### 4. Install System Dependencies

#### Ubuntu/Debian

```bash
sudo apt-get update
sudo apt-get install -y \
    ffmpeg \
    libsndfile1 \
    libfftw3-dev \
    pkg-config \
    gcc \
    g++ \
    libasound2-dev \
    portaudio19-dev
```

#### CentOS/RHEL

```bash
sudo yum update
sudo yum install -y \
    ffmpeg \
    libsndfile \
    fftw3-devel \
    pkgconfig \
    gcc \
    gcc-c++ \
    alsa-lib-devel \
    portaudio-devel
```

#### macOS

```bash
# Install Homebrew if not already installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install dependencies
brew install ffmpeg libsndfile fftw portaudio
```

#### Windows

```bash
# Install Chocolatey if not already installed
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Install dependencies
choco install ffmpeg
```

### 5. Verify Installation

```bash
# Run basic tests
python run_tests.py --unit-only

# Test example scripts
python embedding_pipeline.py
python async_audio_analyzers.py
```

## 🔧 Advanced Installation

### Development Installation

For development work, install additional development dependencies:

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Install pre-commit hooks
pre-commit install

# Install additional tools
pip install jupyter notebook ipython
```

### Production Installation

For production deployments:

```bash
# Install production dependencies only
pip install -r requirements.txt

# Set environment variables
export QUANTUM_AUDIO_ENV=production
export QUANTUM_AUDIO_LOG_LEVEL=INFO
export QUANTUM_AUDIO_MAX_WORKERS=4
```

### Docker Installation

#### Using Docker Compose

```bash
# Build and run with Docker Compose
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

#### Manual Docker Build

```bash
# Build Docker image
docker build -t quantum-audio:2.0.0 .

# Run container
docker run -p 8000:8000 -p 8080:8080 \
  -v $(pwd)/data:/data \
  -v $(pwd)/models:/app/models \
  quantum-audio:2.0.0
```

### Kubernetes Installation

```bash
# Apply Kubernetes manifests
kubectl apply -f k8s-namespace.yaml
kubectl apply -f k8s-configmap.yaml
kubectl apply -f k8s-secret.yaml
kubectl apply -f k8s-deployment.yaml
kubectl apply -f k8s-service.yaml

# Check deployment status
kubectl get pods -n quantum-audio
kubectl get services -n quantum-audio
```

## 🧪 Testing Installation

### Run Basic Tests

```bash
# Run all tests
python run_tests.py

# Run specific test categories
python run_tests.py --unit-only
python run_tests.py --integration-only
python run_tests.py --performance-only
```

### Test Individual Components

```bash
# Test embedding pipeline
python run_tests.py --component embedding_pipeline

# Test audio analyzers
python run_tests.py --component async_audio_analyzers

# Test error healing framework
python run_tests.py --component error_healing_framework

# Test quantum audio service
python run_tests.py --component quantum_audio_service

# Test feature store
python run_tests.py --component quantum_feature_store
```

### Test Example Scripts

```bash
# Run example scripts
python run_tests.py --examples
```

## 🔧 Configuration

### Environment Variables

Set these environment variables for your installation:

```bash
# Core configuration
export QUANTUM_AUDIO_ENV=production
export QUANTUM_AUDIO_CONFIG=/path/to/config.yaml
export QUANTUM_AUDIO_DATA_DIR=/data
export QUANTUM_AUDIO_LOG_LEVEL=INFO

# Performance settings
export QUANTUM_AUDIO_MAX_WORKERS=4
export QUANTUM_AUDIO_MEMORY_LIMIT=4096
export QUANTUM_AUDIO_TIMEOUT=300

# Feature store settings
export QUANTUM_AUDIO_FEATURE_DB_PATH=/data/features.db
export QUANTUM_AUDIO_VECTOR_INDEX_PATH=/data/indexes/

# Model paths
export QUANTUM_AUDIO_MODEL_PATH=/models/
export QUANTUM_AUDIO_SCALER_PATH=/models/audio_scaler.pkl
export QUANTUM_AUDIO_PCA_PATH=/models/audio_pca.pkl

# Monitoring
export QUANTUM_AUDIO_ENABLE_METRICS=true
export QUANTUM_AUDIO_METRICS_PORT=8080
```

### Configuration File

Create a configuration file `config.yaml`:

```yaml
# Quantum Audio Processing System Configuration
service_name: "quantum-audio-service"
version: "2.0.0"
debug: false
log_level: "INFO"

audio:
  sample_rate: 22050
  max_duration: 600.0
  min_duration: 0.1
  normalize_audio: true
  remove_silence: true
  mono_conversion: true
  supported_formats: ["wav", "mp3", "flac", "ogg"]

spectral:
  n_fft: 2048
  hop_length: 512
  window: "hann"
  compute_phase: false
  extract_features: true
  mfcc_coefficients: 13

bpm:
  method: "librosa"
  max_tempo: 300.0
  confidence_threshold: 0.5
  aggregate_beat_times: false

embedding:
  normalize: true
  cache_size: 1000
  enable_caching: true
  normalization_tolerance: 1e-12

performance:
  max_workers: 4
  processing_mode: "balanced"
  memory_limit_mb: 4096
  timeout_seconds: 300
  enable_profiling: true
```

## 🚨 Troubleshooting

### Common Issues

#### 1. Import Errors

```bash
# Error: ModuleNotFoundError: No module named 'librosa'
pip install librosa

# Error: ModuleNotFoundError: No module named 'faiss'
pip install faiss-cpu

# Error: ModuleNotFoundError: No module named 'soundfile'
pip install soundfile
```

#### 2. System Library Errors

```bash
# Error: libsndfile not found
sudo apt-get install libsndfile1-dev

# Error: FFTW not found
sudo apt-get install libfftw3-dev

# Error: PortAudio not found
sudo apt-get install portaudio19-dev
```

#### 3. Memory Issues

```bash
# Reduce memory usage
export QUANTUM_AUDIO_MEMORY_LIMIT=2048
export QUANTUM_AUDIO_MAX_WORKERS=2

# Or modify configuration
# performance:
#   memory_limit_mb: 2048
#   max_workers: 2
```

#### 4. Performance Issues

```bash
# Enable profiling
export QUANTUM_AUDIO_ENABLE_PROFILING=true

# Check system resources
htop
nvidia-smi  # If using GPU
```

### Debug Mode

Enable debug mode for detailed logging:

```bash
export QUANTUM_AUDIO_DEBUG=true
export QUANTUM_AUDIO_LOG_LEVEL=DEBUG
```

### Health Checks

Run health checks to verify installation:

```bash
# Check system requirements
python -c "import numpy, scipy, librosa, faiss; print('All dependencies OK')"

# Check audio processing
python -c "import soundfile; print('Audio libraries OK')"

# Check async support
python -c "import asyncio; print('Async support OK')"
```

## 📊 Performance Tuning

### Optimize for Your Environment

#### High-Performance Setup

```yaml
performance:
  max_workers: 8
  processing_mode: "precision"
  memory_limit_mb: 8192
  enable_profiling: true
  cache_size: 5000
```

#### Resource-Constrained Setup

```yaml
performance:
  max_workers: 2
  processing_mode: "fast"
  memory_limit_mb: 2048
  enable_profiling: false
  cache_size: 1000
```

### GPU Acceleration (Optional)

For GPU acceleration, install CUDA dependencies:

```bash
# Install GPU version of FAISS
pip install faiss-gpu

# Set environment variable
export QUANTUM_AUDIO_USE_GPU=true
```

## 🔒 Security Considerations

### Production Security

1. **File Permissions**

```bash
# Secure file permissions
chmod 600 config.yaml
chmod 700 data/
chmod 700 models/
```

2. **Network Security**

```bash
# Firewall rules
sudo ufw allow 8000/tcp  # API port
sudo ufw allow 8080/tcp  # Metrics port
```

3. **Authentication**

```bash
# Set secure API keys
export QUANTUM_AUDIO_API_KEY=your-secure-api-key
export QUANTUM_AUDIO_SECRET_KEY=your-secure-secret-key
```

## 📈 Monitoring Setup

### Enable Monitoring

```bash
# Install monitoring dependencies
pip install prometheus-client

# Set monitoring environment variables
export QUANTUM_AUDIO_ENABLE_METRICS=true
export QUANTUM_AUDIO_METRICS_PORT=8080
export QUANTUM_AUDIO_ENABLE_HEALTH_CHECKS=true
```

### Health Check Endpoint

Access health checks at:

- `http://localhost:8000/health`
- `http://localhost:8080/metrics`

## 🎉 Next Steps

After successful installation:

1. **Read the Documentation**: Explore the [component guides](components/) and [API reference](api/)
2. **Run Examples**: Try the [basic usage examples](examples/basic_usage.md)
3. **Configure for Production**: Follow the [production setup guide](deployment/production_setup.md)
4. **Set Up Monitoring**: Configure [monitoring and observability](deployment/monitoring.md)
5. **Join the Community**: Contribute to the project or report issues

## 📞 Support

If you encounter issues during installation:

1. **Check the Troubleshooting section** above
2. **Review the logs** for detailed error messages
3. **Search existing issues** in the project repository
4. **Create a new issue** with detailed information about your environment

---

**Quantum Audio Processing System** - Ready for production! 🎵✨
