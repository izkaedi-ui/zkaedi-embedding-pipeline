#!/usr/bin/env python3
"""
Real-World Cascade Test Runner
==============================

Simple runner for the comprehensive real-world cascade test suite.
"""

import asyncio
import sys

# Add current directory to path
sys.path.append('.')


async def main():
    """Run the real-world cascade test suite."""
    print("🚀 Universal Faucet - Real-World Cascade Test")
    print("=" * 50)
    
    try:
        # Import and run the test suite
        from real_world_cascade_test import RealWorldCascadeTest
        
        test_suite = RealWorldCascadeTest()
        report = await test_suite.run_comprehensive_test()
        
        # Display results
        print("\n📊 Test Results Summary")
        print("=" * 50)
        summary = report['test_summary']
        print(f"Total Scenarios: {summary['total_scenarios']}")
        print(f"Successful Scenarios: {summary['successful_scenarios']}")
        print(f"Success Rate: {summary['success_rate']:.2%}")
        print(f"Total Duration: {summary['total_duration']:.2f}s")
        print(f"Total Errors: {summary['total_errors']}")
        print(f"Avg Recovery Time: {summary['avg_recovery_time']:.2f}s")
        
        print("\n🎯 Recommendations")
        print("=" * 50)
        for recommendation in report['recommendations']:
            print(f"• {recommendation}")
        
        print("\n📈 Scenario Results")
        print("=" * 50)
        for scenario, result in report['scenario_results'].items():
            status = "✅ PASS" if result.get('success', False) else "❌ FAIL"
            scenario_name = scenario.replace('_', ' ').title()
            print(f"{scenario_name}: {status}")
            
            if 'metrics' in result:
                metrics = result['metrics']
                for key, value in metrics.items():
                    if isinstance(value, float):
                        print(f"  {key}: {value:.3f}")
                    else:
                        print(f"  {key}: {value}")
        
        # Final verdict
        if summary['success_rate'] >= 0.8:
            print("\n🎉 Real-World Test Suite PASSED!")
            print("✅ System is production-ready!")
            return True
        else:
            print("\n⚠️ Real-World Test Suite needs improvement.")
            print("❌ System requires fixes before production deployment.")
            return False
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure all cascade components are available.")
        return False
    except Exception as e:
        print(f"❌ Test suite failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1) 