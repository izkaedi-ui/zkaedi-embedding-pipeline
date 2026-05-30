import os
import torch
from transformers import ClapModel, ClapProcessor, AutoTokenizer
from pathlib import Path

# Set up models directory
models_dir = Path("models")
models_dir.mkdir(exist_ok=True)

audio_onnx_path = models_dir / "clap_audio.onnx"
text_onnx_path = models_dir / "clap_text.onnx"

print("Loading laion/clap-htsat-unfused model and processor...")
model = ClapModel.from_pretrained("laion/clap-htsat-unfused")
model.eval()

# Explicit wrappers to guarantee tensor outputs under ONNX
class ClapAudioONNXWrapper(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.audio_model = model.audio_model
        self.audio_projection = model.audio_projection
        
    def forward(self, input_features):
        outputs = self.audio_model(input_features)
        pooler_output = outputs[1]
        projected = self.audio_projection(pooler_output)
        return projected

class ClapTextONNXWrapper(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.text_model = model.text_model
        self.text_projection = model.text_projection
        
    def forward(self, input_ids, attention_mask):
        outputs = self.text_model(input_ids, attention_mask)
        pooler_output = outputs[1]
        projected = self.text_projection(pooler_output)
        return projected

# 1. Export Audio Model
print("Exporting Audio model to ONNX...")
dummy_input_features = torch.zeros(1, 1, 1001, 64) # mel spectrogram shape expected by htsat (1001 frames, 64 bins)
audio_wrapper = ClapAudioONNXWrapper(model)

with torch.no_grad():
    torch.onnx.export(
        audio_wrapper,
        dummy_input_features,
        str(audio_onnx_path),
        input_names=["input_features"],
        output_names=["audio_features"],
        dynamic_axes={
            "input_features": {0: "batch_size", 1: "channels"},
            "audio_features": {0: "batch_size"}
        },
        opset_version=14
    )
print(f"Successfully exported Audio model to {audio_onnx_path}")

# 2. Export Text Model
print("Exporting Text model to ONNX...")
dummy_input_ids = torch.ones(1, 77, dtype=torch.long)
dummy_attention_mask = torch.ones(1, 77, dtype=torch.long)
text_wrapper = ClapTextONNXWrapper(model)

with torch.no_grad():
    torch.onnx.export(
        text_wrapper,
        (dummy_input_ids, dummy_attention_mask),
        str(text_onnx_path),
        input_names=["input_ids", "attention_mask"],
        output_names=["text_features"],
        dynamic_axes={
            "input_ids": {0: "batch_size", 1: "sequence_length"},
            "attention_mask": {0: "batch_size", 1: "sequence_length"},
            "text_features": {0: "batch_size"}
        },
        opset_version=14
    )
print(f"Successfully exported Text model to {text_onnx_path}")
print("All exports completed successfully!")
