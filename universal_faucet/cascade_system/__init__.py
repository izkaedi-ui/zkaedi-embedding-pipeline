"""
Cascade System - Modular Architecture
====================================

A comprehensive cascade control system with advanced error handling,
circuit breakers, drift detection, and optimization capabilities.

Version: 2.0.0
Author: Universal Faucet Team
"""

__version__ = "2.0.0"
__author__ = "Universal Faucet Team"

# Core imports
from .core.circuit_breaker import (
    CascadeCircuitBreaker, CascadeEvent, CascadeContext, CascadeResult
)
from .core.error_handler import CascadeErrorHandler
from .core.fallback_system import CascadingFallbackSystem, CascadeFallbackSystem
from .core.drift_detection import CascadeDriftDetector, CascadeDriftDetection
from .core.control_plane import CascadeControlPlane

# Optimizer imports
from .optimizers.advanced_optimizer import CascadeAdvancedOptimizer
from .optimizers.quantum_optimizer import CascadeQuantumOptimizer
from .optimizers.hardening import CascadeHardening

# Testing imports
from .testing.real_world_test import SimpleRealWorldTest
from .testing.comprehensive_test import ComprehensiveCascadeTest
from .testing.stress_test import StressTestCascades

# Benchmark imports
from .benchmarks.benchmark import CascadeBenchmark
from .benchmarks.competitive_benchmark import CompetitiveBenchmark

# Deployment imports
from .deployment.deploy import CascadeDeploy
from .deployment.ci_integration import CascadeCIIntegration

__all__ = [
    # Core
    'CascadeCircuitBreaker',
    'CascadeEvent', 
    'CascadeContext',
    'CascadeResult',
    'CascadeErrorHandler',
    'CascadingFallbackSystem',
    'CascadeFallbackSystem',
    'CascadeDriftDetector',
    'CascadeDriftDetection',
    'CascadeControlPlane',
    
    # Optimizers
    'CascadeAdvancedOptimizer',
    'CascadeQuantumOptimizer',
    'CascadeHardening',
    
    # Testing
    'SimpleRealWorldTest',
    'ComprehensiveCascadeTest',
    'StressTestCascades',
    
    # Benchmarks
    'CascadeBenchmark',
    'CompetitiveBenchmark',
    
    # Deployment
    'CascadeDeploy',
    'CascadeCIIntegration',
] 