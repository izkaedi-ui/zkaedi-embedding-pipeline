"""
CLAP ONNX Local Semantic Embedding Extractor
============================================

Local deep semantic audio and text embedding generator using ONNX Runtime
accelerated via GPU (CUDAExecutionProvider) for the RTX 5070 or CPU fallback.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import onnxruntime as ort
from transformers import AutoTokenizer, ClapProcessor

# Type definitions
FloatArray = np.ndarray

class ClapONNXExtractor:
    """Deep semantic audio/text embedding extractor using local CLAP ONNX models."""
    
    def __init__(
        self,
        audio_onnx_path: Union[str, Path] = "models/clap_audio.onnx",
        text_onnx_path: Union[str, Path] = "models/clap_text.onnx",
        model_name: str = "laion/clap-htsat-unfused"
    ):
        self.audio_onnx_path = Path(audio_onnx_path)
        self.text_onnx_path = Path(text_onnx_path)
        self.model_name = model_name
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        
        self.processor: Optional[ClapProcessor] = None
        self.tokenizer: Optional[AutoTokenizer] = None
        self.audio_session: Optional[ort.InferenceSession] = None
        self.text_session: Optional[ort.InferenceSession] = None
        self._is_initialized = False
        
    def initialize(self) -> None:
        """Initialize ONNX sessions and HuggingFace preprocessors."""
        if self._is_initialized:
            return
            
        try:
            self.logger.info("Initializing CLAP preprocessors and ONNX sessions...")
            
            # Load official processor and tokenizer
            self.processor = ClapProcessor.from_pretrained(self.model_name, local_files_only=True)
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, local_files_only=True)
            
            # Set up execution providers to utilize the RTX 5070 GPU via CUDA
            providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
            
            # Load ONNX sessions
            if not self.audio_onnx_path.exists():
                raise FileNotFoundError(f"CLAP Audio ONNX model not found at {self.audio_onnx_path}")
            if not self.text_onnx_path.exists():
                raise FileNotFoundError(f"CLAP Text ONNX model not found at {self.text_onnx_path}")
                
            self.audio_session = ort.InferenceSession(str(self.audio_onnx_path), providers=providers)
            self.text_session = ort.InferenceSession(str(self.text_onnx_path), providers=providers)
            
            # Log selected execution providers
            self.logger.info(f"CLAP Audio ONNX Session Providers: {self.audio_session.get_providers()}")
            self.logger.info(f"CLAP Text ONNX Session Providers: {self.text_session.get_providers()}")
            
            self._is_initialized = True
            self.logger.info("CLAP ONNX Extractor initialized successfully.")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize CLAP ONNX Extractor: {e}")
            raise RuntimeError(f"CLAP ONNX Extractor initialization failed: {e}")
            
    def get_audio_embedding(self, audio_data: FloatArray, sampling_rate: int = 48000) -> FloatArray:
        """
        Generate 512-dimension semantic audio embedding from raw waveform.
        
        Args:
            audio_data: 1D numpy array representing raw audio waveform
            sampling_rate: Audio sampling rate (expected 48000 Hz for CLAP)
            
        Returns:
            512-dimension normalized semantic embedding vector
        """
        if not self._is_initialized:
            self.initialize()
            
        if sampling_rate != 48000:
            import librosa
            self.logger.info(f"Resampling audio from {sampling_rate} Hz to 48000 Hz for CLAP")
            audio_data = librosa.resample(
                audio_data.astype(np.float32),
                orig_sr=sampling_rate,
                target_sr=48000
            )
            sampling_rate = 48000
            
        # Official CLAP htsat unfused expects 48000 Hz input downsampled/padded to 7.19s
        inputs = self.processor(
            audio=audio_data,
            sampling_rate=sampling_rate,
            return_tensors="np"
        )
        
        input_features = inputs["input_features"].astype(np.float32)
        
        # Run ONNX inference
        outputs = self.audio_session.run(
            ["audio_features"],
            {"input_features": input_features}
        )
        
        embedding = outputs[0][0] # Exclude batch dimension
        return embedding
        
    def get_text_embedding(self, text: str) -> FloatArray:
        """
        Generate 512-dimension semantic text embedding for text-to-audio queries.
        
        Args:
            text: Query string (e.g. "dark electronic ambient energy")
            
        Returns:
            512-dimension normalized semantic embedding vector
        """
        if not self._is_initialized:
            self.initialize()
            
        inputs = self.tokenizer(
            text,
            padding="max_length",
            max_length=77,
            truncation=True,
            return_tensors="np"
        )
        
        input_ids = inputs["input_ids"].astype(np.int64)
        attention_mask = inputs["attention_mask"].astype(np.int64)
        
        # Run ONNX inference
        outputs = self.text_session.run(
            ["text_features"],
            {
                "input_ids": input_ids,
                "attention_mask": attention_mask
            }
        )
        
        embedding = outputs[0][0] # Exclude batch dimension
        return embedding
