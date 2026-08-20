"""
conftest.py — Audio Domain Test Configuration
==============================================
Contains CLAP ONNX mock fixtures and audio waveform test data.
Isolated to tests/audio/ so monetization unit tests don't load audio models or ONNX mocks.
"""

from unittest.mock import MagicMock, patch
import numpy as np
import pytest

_MOCK_EMBEDDING_DIM = 512


def _make_clap_mock():
    """Return a fully functional ClapONNXExtractor mock."""
    mock = MagicMock()
    mock._is_initialized = False

    def _initialize():
        mock._is_initialized = True

    def _get_audio_embedding(audio_data, sampling_rate=48000):
        seed = int(np.abs(audio_data).sum() * 1e3) % (2**31)
        rng = np.random.default_rng(seed)
        raw = rng.standard_normal(_MOCK_EMBEDDING_DIM).astype(np.float32)
        return raw / np.linalg.norm(raw)

    def _get_text_embedding(text):
        seed = hash(text) % (2**31)
        rng = np.random.default_rng(abs(seed))
        raw = rng.standard_normal(_MOCK_EMBEDDING_DIM).astype(np.float32)
        return raw / np.linalg.norm(raw)

    mock.initialize.side_effect = _initialize
    mock.get_audio_embedding.side_effect = _get_audio_embedding
    mock.get_text_embedding.side_effect = _get_text_embedding
    return mock


@pytest.fixture(autouse=True)
def mock_clap_onnx_extractor():
    """Session-wide fixture patching ClapONNXExtractor for audio tests."""
    clap_mock = _make_clap_mock()

    with patch("clap_onnx_extractor.ClapONNXExtractor", return_value=clap_mock) as cls_mock:
        cls_mock.return_value = clap_mock
        with patch("embedding_pipeline.ClapONNXExtractor", return_value=clap_mock):
            yield clap_mock


@pytest.fixture
def audio_features_2d(rng):
    """Standard 2D audio feature matrix (1 sample × 128 features)."""
    return rng.standard_normal((1, 128)).astype(np.float64)


@pytest.fixture
def audio_features_1d_waveform(rng):
    """1D raw audio waveform (48000 samples = 1 second @ 48kHz)."""
    return rng.standard_normal(48000).astype(np.float32)
