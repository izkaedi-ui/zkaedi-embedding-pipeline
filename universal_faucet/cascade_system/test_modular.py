#!/usr/bin/env python3
"""
Test Modular Cascade System
==========================

Simple test script to verify the modular cascade system structure.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

def test_imports():
    """Test importing all cascade system components."""
    print("🧪 Testing Cascade System Imports...")
    
    try:
        # Test core imports
        from cascade_system.core.circuit_breaker import CascadeCircuitBreaker
        print("✅ Core circuit_breaker imported successfully")
        
        from cascade_system.core.error_handler import CascadeErrorHandler
        print("✅ Core error_handler imported successfully")
        
        from cascade_system.core.fallback_system import CascadeFallbackSystem
        print("✅ Core fallback_system imported successfully")
        
        from cascade_system.core.drift_detection import CascadeDriftDetection
        print("✅ Core drift_detection imported successfully")
        
        from cascade_system.core.control_plane import CascadeControlPlane
        print("✅ Core control_plane imported successfully")
        
        # Test optimizer imports
        from cascade_system.optimizers.advanced_optimizer import CascadeAdvancedOptimizer
        print("✅ Optimizer advanced_optimizer imported successfully")
        
        from cascade_system.optimizers.quantum_optimizer import CascadeQuantumOptimizer
        print("✅ Optimizer quantum_optimizer imported successfully")
        
        from cascade_system.optimizers.hardening import CascadeHardening
        print("✅ Optimizer hardening imported successfully")
        
        # Test testing imports
        from cascade_system.testing.real_world_test import SimpleRealWorldTest
        print("✅ Testing real_world_test imported successfully")
        
        from cascade_system.testing.comprehensive_test import ComprehensiveCascadeTest
        print("✅ Testing comprehensive_test imported successfully")
        
        from cascade_system.testing.stress_test import StressTestCascades
        print("✅ Testing stress_test imported successfully")
        
        # Test benchmark imports
        from cascade_system.benchmarks.benchmark import CascadeBenchmark
        print("✅ Benchmark benchmark imported successfully")
        
        from cascade_system.benchmarks.competitive_benchmark import CompetitiveBenchmark
        print("✅ Benchmark competitive_benchmark imported successfully")
        
        # Test deployment imports
        from cascade_system.deployment.deploy import CascadeDeploy
        print("✅ Deployment deploy imported successfully")
        
        from cascade_system.deployment.ci_integration import CascadeCIIntegration
        print("✅ Deployment ci_integration imported successfully")
        
        print("\n🎉 All imports successful! Modular structure is working correctly.")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def show_structure():
    """Show the modular structure."""
    print("\n📁 CASCADE SYSTEM MODULAR STRUCTURE")
    print("=" * 50)
    
    structure = """
cascade_system/
├── __init__.py              # Main package initialization
├── launcher.py              # Main launcher script
├── test_modular.py          # This test script
├── README.md               # Documentation
│
├── core/                   # Core cascade components
│   ├── __init__.py
│   ├── circuit_breaker.py  # Circuit breaker implementation
│   ├── error_handler.py    # Error handling system
│   ├── fallback_system.py  # Fallback mechanisms
│   ├── drift_detection.py  # Drift detection algorithms
│   └── control_plane.py    # Control plane orchestration
│
├── optimizers/             # Advanced optimization components
│   ├── __init__.py
│   ├── advanced_optimizer.py    # Advanced optimization
│   ├── quantum_optimizer.py     # Quantum optimization
│   └── hardening.py             # System hardening
│
├── testing/                # Comprehensive testing suite
│   ├── __init__.py
│   ├── real_world_test.py      # Real-world testing
│   ├── comprehensive_test.py   # Comprehensive testing
│   └── stress_test.py          # Stress testing
│
├── benchmarks/             # Performance benchmarking
│   ├── __init__.py
│   ├── benchmark.py            # Benchmark suite
│   └── competitive_benchmark.py # Competitive analysis
│
├── deployment/             # Deployment and CI/CD
│   ├── __init__.py
│   ├── deploy.py               # Deployment automation
│   └── ci_integration.py       # CI/CD integration
│
└── docs/                   # Documentation
    ├── guides/
    ├── examples/
    └── api/
"""
    print(structure)

def main():
    """Main test function."""
    print("🎛️ CASCADE SYSTEM MODULAR TEST")
    print("=" * 50)
    
    # Show structure
    show_structure()
    
    # Test imports
    success = test_imports()
    
    if success:
        print("\n✅ Modular cascade system is ready for use!")
        print("\n🚀 Next steps:")
        print("   • Run: python launcher.py list")
        print("   • Run: python launcher.py benchmark")
        print("   • Run: python launcher.py competitive")
        print("   • Run: python launcher.py test")
    else:
        print("\n❌ Modular cascade system needs fixes!")
        print("   • Check import paths")
        print("   • Verify file locations")
        print("   • Review module structure")

if __name__ == "__main__":
    main() 