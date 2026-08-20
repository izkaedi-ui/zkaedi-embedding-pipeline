"""
Unit and integration tests for Topological Acoustics & Quantum-Walk Feature Extraction
======================================================================================
"""

import asyncio
import numpy as np
import pytest

from embedding_pipeline import (
    QuantumEmbeddingExtractor,
    QuantumNormalizer,
    TopologicalAcousticExtractor,
    ValidationError
)
from scratch.coupled_multiverse import QuantumWalkSpectralAnalyzer


class TestTopologicalAcousticExtractor:
    """Test TopologicalAcousticExtractor functionality and safety limits."""

    def setup_method(self):
        self.extractor = TopologicalAcousticExtractor(grid_x=32, grid_y=24, steps=5)

    def test_extract_empty_waveform(self):
        """Test extraction on empty/zero waveform returns clean zero embedding."""
        empty_wave = np.zeros(1000)
        emb = self.extractor.extract_topological_features(empty_wave, sr=22050)
        assert len(emb) == 512
        np.testing.assert_array_equal(emb, np.zeros(512))

    def test_extract_non_finite_waveform(self):
        """Test extraction handles non-finite waveform values gracefully."""
        nan_wave = np.array([1.0, np.nan, -1.0, np.inf])
        emb = self.extractor.extract_topological_features(nan_wave, sr=22050)
        assert len(emb) == 512
        assert np.all(np.isfinite(emb))

    def test_extract_synthetic_waveform(self):
        """Test extraction runs successfully on synthetic sine wave."""
        t = np.linspace(0, 0.5, 4000)
        wave = np.sin(2 * np.pi * 440 * t)
        emb = self.extractor.extract_topological_features(wave, sr=8000)
        assert len(emb) == 512
        assert np.all(np.isfinite(emb))


class TestQuantumWalkSpectralAnalyzer:
    """Test QuantumWalkSpectralAnalyzer unitary conservation and boundaries."""

    def setup_method(self):
        self.analyzer = QuantumWalkSpectralAnalyzer(steps=5)

    def test_qw_probability_conservation(self):
        """Test that probability density of quantum walk sum equals 1.0 (unitary)."""
        # Create a mock energy field
        H = np.zeros((10, 10))
        H[5, 5] = 2.0  # single peak
        density = self.analyzer.simulate_qw(H)
        
        assert density.shape == (10, 10)
        assert np.all(np.isfinite(density))
        # Total probability must sum to 1.0 within numerical float tolerance
        assert np.sum(density) == pytest.approx(1.0, abs=1e-12)


class TestPipelineIntegration:
    """Test integration of topological mode inside the main QuantumEmbeddingExtractor."""

    @pytest.mark.asyncio
    async def test_topological_pipeline_extraction(self):
        """Test pipeline extraction under topological mode with normalizer validation."""
        extractor = QuantumEmbeddingExtractor(
            cache_size=10,
            enable_caching=True,
            extraction_mode="topological"
        )
        await extractor.initialize()

        # 1D Raw waveform input
        wave = np.random.randn(2000).astype(np.float64)
        
        # Test extraction and normalizer
        emb, metrics = await extractor.extract_embeddings(wave, normalize=True)
        
        assert emb.shape == (512,)
        assert np.all(np.isfinite(emb))
        assert np.linalg.norm(emb) == pytest.approx(1.0, abs=1e-6)
        assert metrics.output_shape == (512,)
        assert not metrics.cache_hit

        # Test cache hit on second run
        emb2, metrics2 = await extractor.extract_embeddings(wave, normalize=True)
        assert metrics2.cache_hit
        np.testing.assert_array_equal(emb, emb2)

        await extractor.cleanup()

    @pytest.mark.asyncio
    async def test_mode_switching(self):
        """Test switching modes on the fly during extract_embeddings calls."""
        extractor = QuantumEmbeddingExtractor(
            cache_size=10,
            enable_caching=False,
            extraction_mode="topological"
        )
        await extractor.initialize()

        wave = np.random.randn(2000).astype(np.float64)

        # Force mode to clap on execution (uses the conftest.py auto-patch mock)
        emb_clap, metrics_clap = await extractor.extract_embeddings(wave, extraction_mode="clap")
        assert emb_clap.shape == (512,)
        
        # Force mode to topological on execution
        emb_top, metrics_top = await extractor.extract_embeddings(wave, extraction_mode="topological")
        assert emb_top.shape == (512,)

        await extractor.cleanup()
