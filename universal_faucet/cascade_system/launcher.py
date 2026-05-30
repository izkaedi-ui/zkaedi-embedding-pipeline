#!/usr/bin/env python3
"""
Cascade System Launcher
======================

Main launcher for the modular cascade system with easy access
to all components and functionality.
"""

import sys
import asyncio
import argparse
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from cascade_system import (
    # Core components
    CascadeCircuitBreaker,
    CascadeErrorHandler,
    CascadeFallbackSystem,
    CascadeDriftDetection,
    CascadeControlPlane,
    
    # Optimizers
    CascadeAdvancedOptimizer,
    CascadeQuantumOptimizer,
    CascadeHardening,
    
    # Testing
    SimpleRealWorldTest,
    ComprehensiveCascadeTest,
    StressTestCascades,
    
    # Benchmarks
    CascadeBenchmark,
    CompetitiveBenchmark,
    
    # Deployment
    CascadeDeploy,
    CascadeCIIntegration,
)


class CascadeSystemLauncher:
    """Main launcher for the cascade system."""
    
    def __init__(self):
        self.components = {
            'core': {
                'circuit_breaker': CascadeCircuitBreaker,
                'error_handler': CascadeErrorHandler,
                'fallback_system': CascadeFallbackSystem,
                'drift_detection': CascadeDriftDetection,
                'control_plane': CascadeControlPlane,
            },
            'optimizers': {
                'advanced_optimizer': CascadeAdvancedOptimizer,
                'quantum_optimizer': CascadeQuantumOptimizer,
                'hardening': CascadeHardening,
            },
            'testing': {
                'real_world_test': SimpleRealWorldTest,
                'comprehensive_test': ComprehensiveCascadeTest,
                'stress_test': StressTestCascades,
            },
            'benchmarks': {
                'benchmark': CascadeBenchmark,
                'competitive_benchmark': CompetitiveBenchmark,
            },
            'deployment': {
                'deploy': CascadeDeploy,
                'ci_integration': CascadeCIIntegration,
            }
        }
    
    def list_components(self):
        """List all available components."""
        print("🎛️ CASCADE SYSTEM COMPONENTS")
        print("=" * 50)
        
        for category, components in self.components.items():
            print(f"\n📁 {category.upper()}:")
            for name, component in components.items():
                print(f"   • {name}: {component.__name__}")
    
    async def run_benchmark(self):
        """Run cascade benchmark suite."""
        print("🚀 Running Cascade Benchmark Suite...")
        benchmark = CascadeBenchmark()
        results = await benchmark.run_benchmark_suite(iterations=3)
        print("✅ Benchmark complete!")
        return results
    
    async def run_competitive_analysis(self):
        """Run competitive analysis."""
        print("🏆 Running Competitive Analysis...")
        from cascade_system.benchmarks.competitive_benchmark import (
            run_competitive_benchmark
        )
        run_competitive_benchmark()
        print("✅ Competitive analysis complete!")
    
    async def run_real_world_test(self):
        """Run real-world cascade test."""
        print("🌍 Running Real-World Cascade Test...")
        test = SimpleRealWorldTest()
        results = await test.run_comprehensive_test()
        print("✅ Real-world test complete!")
        return results
    
    def show_help(self):
        """Show help information."""
        print("""
🎛️ CASCADE SYSTEM LAUNCHER
==========================

Usage:
  python launcher.py [command] [options]

Commands:
  list                    - List all available components
  benchmark              - Run cascade benchmark suite
  competitive            - Run competitive analysis
  test                   - Run real-world cascade test
  help                   - Show this help message

Examples:
  python launcher.py list
  python launcher.py benchmark
  python launcher.py competitive
  python launcher.py test
        """)
    
    async def main(self, args):
        """Main launcher function."""
        if args.command == 'list':
            self.list_components()
        elif args.command == 'benchmark':
            await self.run_benchmark()
        elif args.command == 'competitive':
            await self.run_competitive_analysis()
        elif args.command == 'test':
            await self.run_real_world_test()
        elif args.command == 'help':
            self.show_help()
        else:
            print("❌ Unknown command. Use 'help' for available commands.")
            self.show_help()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Cascade System Launcher")
    parser.add_argument('command', nargs='?', default='help',
                       choices=['list', 'benchmark', 'competitive', 'test', 'help'],
                       help='Command to execute')
    
    args = parser.parse_args()
    
    launcher = CascadeSystemLauncher()
    asyncio.run(launcher.main(args))


if __name__ == "__main__":
    main() 