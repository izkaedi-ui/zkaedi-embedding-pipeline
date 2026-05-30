import asyncio
import numpy as np
import tempfile
import os
from pathlib import Path
from quantum_audio_service import QuantumAudioProcessingService, ServiceConfig, AudioConfig, SpectralConfig, BPMConfig, EmbeddingConfig, PerformanceConfig

async def test_workflow():
    service_config = ServiceConfig(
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

    # Generate synthetic audio data
    sample_rate = 22050
    duration = 5.0  # 5 seconds
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    beat_frequency = 2.0  # 2 Hz beat (120 BPM)
    envelope = 0.5 * (1 + np.sin(2 * np.pi * beat_frequency * t))
    audio_data = envelope * (np.sin(2 * np.pi * 440 * t) + 0.5 * np.sin(2 * np.pi * 880 * t))

    print("Initializing service...")
    service = QuantumAudioProcessingService(config=service_config)
    await service.initialize()
    print("Service initialized!")

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
        import soundfile as sf
        sf.write(temp_file.name, audio_data, sample_rate)
        temp_path = temp_file.name
    
    try:
        print("Processing audio file...")
        results = await service.process_audio_file(
            temp_path,
            include_spectral=True,
            include_bpm=True,
            include_embeddings=True,
        )
        print("Processing complete!")
        print(f"Success: {results.get('success')}")
        print(f"Errors: {results.get('errors')}")
        print(f"Embeddings: {results.get('embeddings') is not None}")
        if results.get('embeddings'):
            print(f"Embedding shape: {len(results['embeddings']['vector'])}")
            
    except Exception as e:
        print(f"Exception raised: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
        await service.shutdown()

if __name__ == "__main__":
    asyncio.run(test_workflow())
