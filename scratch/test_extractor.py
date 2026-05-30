import numpy as np
import sys
from clap_onnx_extractor import ClapONNXExtractor

try:
    print("Initializing ClapONNXExtractor...")
    extractor = ClapONNXExtractor()
    extractor.initialize()
    print("✅ Extractor initialized successfully!")
    
    # 1. Test audio embedding
    print("Generating audio embedding...")
    mock_audio = np.random.randn(48000 * 5) # 5 seconds of random sound at 48kHz
    audio_emb = extractor.get_audio_embedding(mock_audio, sampling_rate=48000)
    print(f"✅ Generated audio embedding! Shape: {audio_emb.shape}")
    assert audio_emb.shape == (512,), f"Invalid audio embedding shape: {audio_emb.shape}"
    
    # 2. Test text embedding
    print("Generating text embedding...")
    query = "dark electronic beats with ambient energy"
    text_emb = extractor.get_text_embedding(query)
    print(f"✅ Generated text embedding! Shape: {text_emb.shape}")
    assert text_emb.shape == (512,), f"Invalid text embedding shape: {text_emb.shape}"
    
    print("All extractor validation checks PASSED successfully!")
    
except Exception as e:
    print(f"❌ Error occurred: {e}")
    sys.exit(1)
