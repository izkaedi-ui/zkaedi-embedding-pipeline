"""
conftest.py — Global Test Configuration
========================================
Lightweight global configuration shared across test domains.
Domain-specific fixtures live in tests/monetization/conftest.py and tests/audio/conftest.py.
"""

import numpy as np
import pytest


@pytest.fixture
def rng():
    """Standard numpy random generator fixture."""
    return np.random.default_rng(42)
