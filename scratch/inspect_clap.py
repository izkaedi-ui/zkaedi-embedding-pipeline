import torch
import numpy as np
from transformers import ClapModel, ClapProcessor

model = ClapModel.from_pretrained("laion/clap-htsat-unfused")
processor = ClapProcessor.from_pretrained("laion/clap-htsat-unfused")

mock_audio = np.random.randn(48000 * 5)
inputs = processor(audio=mock_audio, sampling_rate=48000, return_tensors="pt")

print("input_features shape:", inputs["input_features"].shape)

# Let's inspect get_audio_features output
with torch.no_grad():
    res = model.get_audio_features(input_features=inputs["input_features"])
    print("res type:", type(res))
    if hasattr(res, "shape"):
        print("res shape:", res.shape)
    else:
        print("res keys/attrs:", dir(res))
        
    # Let's check text features too
    text_inputs = processor(text=["hello"], return_tensors="pt")
    res_text = model.get_text_features(**text_inputs)
    print("res_text type:", type(res_text))
    if hasattr(res_text, "shape"):
        print("res_text shape:", res_text.shape)
