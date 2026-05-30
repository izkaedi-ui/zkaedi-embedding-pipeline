import torch
import numpy as np
from transformers import ClapModel, ClapProcessor

model = ClapModel.from_pretrained("laion/clap-htsat-unfused")
processor = ClapProcessor.from_pretrained("laion/clap-htsat-unfused")

mock_audio = np.random.randn(48000 * 5)
inputs = processor(audio=mock_audio, sampling_rate=48000, return_tensors="pt")

print("input_features shape:", inputs["input_features"].shape)

with torch.no_grad():
    audio_outputs = model.get_audio_features(**inputs)
    print("PyTorch get_audio_features shape:", audio_outputs.shape)
