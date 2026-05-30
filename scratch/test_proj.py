import torch
import numpy as np
from transformers import ClapModel, ClapProcessor

model = ClapModel.from_pretrained("laion/clap-htsat-unfused")
processor = ClapProcessor.from_pretrained("laion/clap-htsat-unfused")

audio_inputs = processor(audio=np.random.randn(48000 * 5), sampling_rate=48000, return_tensors="pt")
text_inputs = processor(text=["electronic beats"], return_tensors="pt")

with torch.no_grad():
    # 1. Audio
    audio_outputs = model.audio_model(audio_inputs["input_features"])
    print("audio_model pooler_output shape:", audio_outputs.pooler_output.shape)
    audio_embed = model.audio_projection(audio_outputs.pooler_output)
    print("audio_projection output shape:", audio_embed.shape)
    
    # 2. Text
    text_outputs = model.text_model(text_inputs["input_ids"], text_inputs["attention_mask"])
    print("text_model pooler_output shape:", text_outputs.pooler_output.shape)
    text_embed = model.text_projection(text_outputs.pooler_output)
    print("text_projection output shape:", text_embed.shape)
