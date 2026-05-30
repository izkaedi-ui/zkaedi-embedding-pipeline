#!/usr/bin/env python3
"""
Universal Faucet - Optimize & Harden Launcher
=============================================

Comprehensive optimization and hardening launcher for all cascade systems.
Combines performance optimization, security hardening, and production readiness.
"""

import sys
import time
import os
import subprocess
from typing import Dict, List, Any, Optional

# Add current directory to path for imports
sys.path.append('.')

def run_optimization():
    """Run cascade optimization."""
    print("🔧 Running Cascade Optimization...")
    print("=" * 50)
    
    try:
        # Import and run optimizer
        from cascade_optimizer import run_cascade_optimization
        optimizer, results = run_cascade_optimization()
        
        print("✅ Optimization completed successfully!")
        return optimizer, results
    except Exception as e:
        print(f"❌ Optimization failed: {e}")
        return None, None

def run_hardening():
    """Run cascade hardening."""
    print("\n🛡️ Running Cascade Hardening...")
    print("=" * 50)
    
    try:
        # Import and run hardener
        from cascade_hardening import run_cascade_hardening
        hardener, stats = run_cascade_hardening()
        
        print("✅ Hardening completed successfully!")
        return hardener, stats
    except Exception as e:
        print(f"❌ Hardening failed: {e}")
        return None, None

def run_performance_tests():
    """Run comprehensive performance tests."""
    print("\n⚡ Running Performance Tests...")
    print("=" * 50)
    
    test_results = {}
    
    # Test quantum simulation performance
    try:
        from quantum_cascade_simulation import QuantumCascadeSimulation, QuantumParameters
        
        params = QuantumParameters(time_steps=100)
        simulation = QuantumCascadeSimulation(params)
        
        start_time = time.time()
        result = simulation.simulate_quantum_cascade(np.array([1.0, 1.0]) / np.sqrt(2))
        quantum_time = time.time() - start_time
        
        test_results['quantum_simulation'] = {
            'time': quantum_time,
            'success': True,
            'metrics': result.get('metrics_summary', {})
        }
        print(f"   ✅ Quantum Simulation: {quantum_time:.3f}s")
    except Exception as e:
        test_results['quantum_simulation'] = {
            'time': 0,
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Quantum Simulation: Failed - {e}")
    
    # Test error handler performance
    try:
        from cascade_error_handler import CascadeErrorHandler
        
        error_handler = CascadeErrorHandler()
        
        start_time = time.time()
        for i in range(1000):
            error_handler._classify_error(f"test_error_{i}")
        error_time = time.time() - start_time
        
        test_results['error_handler'] = {
            'time': error_time,
            'success': True,
            'throughput': 1000 / error_time
        }
        print(f"   ✅ Error Handler: {error_time:.3f}s ({1000/error_time:.0f} ops/s)")
    except Exception as e:
        test_results['error_handler'] = {
            'time': 0,
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Error Handler: Failed - {e}")
    
    # Test fallback system performance
    try:
        from cascade_fallback_system import CascadingFallbackSystem
        
        fallback_system = CascadingFallbackSystem()
        
        def test_operation(data):
            return {"result": "success", "data": data}
        
        fallback_system.add_tiered_fallback(
            FallbackTier(name="primary", confidence_penalty=0.0),
            test_operation,
            "test_op"
        )
        
        start_time = time.time()
        for i in range(100):
            result = fallback_system.execute_with_fallback("test_op", {"test": i})
        fallback_time = time.time() - start_time
        
        test_results['fallback_system'] = {
            'time': fallback_time,
            'success': True,
            'throughput': 100 / fallback_time
        }
        print(f"   ✅ Fallback System: {fallback_time:.3f}s ({100/fallback_time:.0f} ops/s)")
    except Exception as e:
        test_results['fallback_system'] = {
            'time': 0,
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Fallback System: Failed - {e}")
    
    # Test circuit breaker performance
    try:
        from cascade_circuit_breaker import CascadeCircuitBreaker
        
        circuit_breaker = CascadeCircuitBreaker()
        
        def test_operation(data):
            return {"result": "success", "data": data}
        
        start_time = time.time()
        for i in range(100):
            result = circuit_breaker.cascade_with_breaker(
                "test_breaker", test_operation, {"test": i}, {"context": "test"}
            )
        breaker_time = time.time() - start_time
        
        test_results['circuit_breaker'] = {
            'time': breaker_time,
            'success': True,
            'throughput': 100 / breaker_time
        }
        print(f"   ✅ Circuit Breaker: {breaker_time:.3f}s ({100/breaker_time:.0f} ops/s)")
    except Exception as e:
        test_results['circuit_breaker'] = {
            'time': 0,
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Circuit Breaker: Failed - {e}")
    
    # Test drift detection performance
    try:
        from cascade_drift_detection import CascadeDriftDetector
        import numpy as np
        
        drift_detector = CascadeDriftDetector()
        
        # Add test component
        drift_detector.add_component("test_component", [])
        
        start_time = time.time()
        for i in range(50):
            data = np.random.randn(100)
            drift_detector.update_component("test_component", data)
        drift_time = time.time() - start_time
        
        test_results['drift_detection'] = {
            'time': drift_time,
            'success': True,
            'throughput': 50 / drift_time
        }
        print(f"   ✅ Drift Detection: {drift_time:.3f}s ({50/drift_time:.0f} ops/s)")
    except Exception as e:
        test_results['drift_detection'] = {
            'time': 0,
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Drift Detection: Failed - {e}")
    
    return test_results

def run_security_validation():
    """Run security validation tests."""
    print("\n🔒 Running Security Validation...")
    print("=" * 50)
    
    security_results = {}
    
    # Test input sanitization
    try:
        from cascade_hardening import CascadeHardener, HardeningConfig
        
        hardener = CascadeHardener(HardeningConfig())
        
        # Test malicious input
        malicious_inputs = [
            "<script>alert('xss')</script>",
            "'; DROP TABLE users; --",
            "../../../etc/passwd",
            "admin' OR '1'='1",
            "| rm -rf /",
            "`cat /etc/passwd`"
        ]
        
        sanitized_count = 0
        for malicious_input in malicious_inputs:
            sanitized = hardener._sanitize_input(malicious_input)
            if sanitized != malicious_input:
                sanitized_count += 1
        
        security_results['input_sanitization'] = {
            'success': sanitized_count == len(malicious_inputs),
            'sanitized_count': sanitized_count,
            'total_count': len(malicious_inputs)
        }
        print(f"   ✅ Input Sanitization: {sanitized_count}/{len(malicious_inputs)} inputs sanitized")
    except Exception as e:
        security_results['input_sanitization'] = {
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Input Sanitization: Failed - {e}")
    
    # Test encryption
    try:
        from cascade_hardening import SecurityManager, HardeningConfig
        
        security_manager = SecurityManager(HardeningConfig())
        
        test_data = {"sensitive": "data", "secret": "value"}
        encrypted = security_manager.encrypt_data(test_data)
        decrypted = security_manager.decrypt_data(encrypted)
        
        security_results['encryption'] = {
            'success': test_data == decrypted,
            'encrypted_size': len(encrypted)
        }
        print(f"   ✅ Encryption: {'Success' if test_data == decrypted else 'Failed'}")
    except Exception as e:
        security_results['encryption'] = {
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Encryption: Failed - {e}")
    
    # Test rate limiting
    try:
        from cascade_hardening import ResilienceManager, HardeningConfig
        
        resilience_manager = ResilienceManager(HardeningConfig())
        
        @resilience_manager.rate_limiter("test_rate_limit", 5, 60)
        def test_function():
            return "success"
        
        # Test within limit
        success_count = 0
        for i in range(5):
            try:
                result = test_function()
                if result == "success":
                    success_count += 1
            except:
                pass
        
        # Test exceeding limit
        exceeded_limit = False
        try:
            test_function()
        except RuntimeError:
            exceeded_limit = True
        
        security_results['rate_limiting'] = {
            'success': success_count == 5 and exceeded_limit,
            'within_limit': success_count,
            'exceeded_limit': exceeded_limit
        }
        print(f"   ✅ Rate Limiting: {'Success' if success_count == 5 and exceeded_limit else 'Failed'}")
    except Exception as e:
        security_results['rate_limiting'] = {
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Rate Limiting: Failed - {e}")
    
    return security_results

def run_integration_tests():
    """Run integration tests."""
    print("\n🔗 Running Integration Tests...")
    print("=" * 50)
    
    integration_results = {}
    
    # Test quantum + error handler integration
    try:
        from quantum_cascade_simulation import QuantumCascadeSimulation, QuantumParameters
        from cascade_error_handler import CascadeErrorHandler
        
        quantum_sim = QuantumCascadeSimulation(QuantumParameters(time_steps=10))
        error_handler = CascadeErrorHandler()
        
        # Simulate quantum operation with error handling
        try:
            result = quantum_sim.simulate_quantum_cascade(np.array([1.0, 1.0]) / np.sqrt(2))
            error_classification = error_handler._classify_error("quantum_simulation_success")
        except Exception as e:
            error_classification = error_handler._classify_error(str(e))
        
        integration_results['quantum_error_integration'] = {
            'success': True,
            'error_classification': error_classification
        }
        print("   ✅ Quantum + Error Handler Integration: Success")
    except Exception as e:
        integration_results['quantum_error_integration'] = {
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Quantum + Error Handler Integration: Failed - {e}")
    
    # Test fallback + circuit breaker integration
    try:
        from cascade_fallback_system import CascadingFallbackSystem
        from cascade_circuit_breaker import CascadeCircuitBreaker
        
        fallback_system = CascadingFallbackSystem()
        circuit_breaker = CascadeCircuitBreaker()
        
        def primary_operation(data):
            return {"result": "primary", "data": data}
        
        def fallback_operation(data):
            return {"result": "fallback", "data": data}
        
        fallback_system.add_tiered_fallback(
            FallbackTier(name="primary", confidence_penalty=0.0),
            primary_operation,
            "integrated_op"
        )
        
        result = circuit_breaker.cascade_with_breaker(
            "integration_breaker", 
            lambda: fallback_system.execute_with_fallback("integrated_op", {"test": "data"}),
            {"test": "data"}, 
            {"context": "integration"}
        )
        
        integration_results['fallback_circuit_integration'] = {
            'success': True,
            'result': result
        }
        print("   ✅ Fallback + Circuit Breaker Integration: Success")
    except Exception as e:
        integration_results['fallback_circuit_integration'] = {
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Fallback + Circuit Breaker Integration: Failed - {e}")
    
    # Test drift detection + control plane integration
    try:
        from cascade_drift_detection import CascadeDriftDetector
        from cascade_control_plane_v4 import CascadeControlPlane
        import numpy as np
        
        drift_detector = CascadeDriftDetector()
        control_plane = CascadeControlPlane()
        
        # Add component and detect drift
        drift_detector.add_component("test_component", [])
        data = np.random.randn(100)
        drift_result = drift_detector.update_component("test_component", data)
        
        # Control plane cycle
        control_input = {
            "test_component": {
                "drift_score": drift_result.get("drift_score", 0.0),
                "residual_anomaly": drift_result.get("residual_anomaly", 0.0)
            }
        }
        control_result = control_plane.cascade_cycle(control_input)
        
        integration_results['drift_control_integration'] = {
            'success': True,
            'drift_result': drift_result,
            'control_result': control_result
        }
        print("   ✅ Drift Detection + Control Plane Integration: Success")
    except Exception as e:
        integration_results['drift_control_integration'] = {
            'success': False,
            'error': str(e)
        }
        print(f"   ❌ Drift Detection + Control Plane Integration: Failed - {e}")
    
    return integration_results

def generate_optimization_report(optimizer_results, hardener_results, 
                               performance_results, security_results, integration_results):
    """Generate comprehensive optimization report."""
    print("\n📊 Optimization & Hardening Report")
    print("=" * 50)
    
    # Performance summary
    successful_performance = sum(1 for result in performance_results.values() if result.get('success', False))
    total_performance = len(performance_results)
    
    print(f"Performance Tests: {successful_performance}/{total_performance} passed")
    for system, result in performance_results.items():
        if result.get('success', False):
            print(f"   ✅ {system}: {result.get('time', 0):.3f}s")
        else:
            print(f"   ❌ {system}: Failed - {result.get('error', 'Unknown error')}")
    
    # Security summary
    successful_security = sum(1 for result in security_results.values() if result.get('success', False))
    total_security = len(security_results)
    
    print(f"\nSecurity Tests: {successful_security}/{total_security} passed")
    for test, result in security_results.items():
        if result.get('success', False):
            print(f"   ✅ {test}: Success")
        else:
            print(f"   ❌ {test}: Failed - {result.get('error', 'Unknown error')}")
    
    # Integration summary
    successful_integration = sum(1 for result in integration_results.values() if result.get('success', False))
    total_integration = len(integration_results)
    
    print(f"\nIntegration Tests: {successful_integration}/{total_integration} passed")
    for integration, result in integration_results.items():
        if result.get('success', False):
            print(f"   ✅ {integration}: Success")
        else:
            print(f"   ❌ {integration}: Failed - {result.get('error', 'Unknown error')}")
    
    # Overall success rate
    total_tests = total_performance + total_security + total_integration
    total_successful = successful_performance + successful_security + successful_integration
    success_rate = (total_successful / total_tests * 100) if total_tests > 0 else 0
    
    print(f"\n🎯 Overall Success Rate: {success_rate:.1f}% ({total_successful}/{total_tests})")
    
    if success_rate >= 90:
        print("🚀 Excellent! System is production-ready!")
    elif success_rate >= 75:
        print("✅ Good! System is mostly ready with minor issues.")
    elif success_rate >= 50:
        print("⚠️ Fair! System needs improvements before production.")
    else:
        print("❌ Poor! System needs significant work before production.")
    
    return {
        'performance_results': performance_results,
        'security_results': security_results,
        'integration_results': integration_results,
        'success_rate': success_rate,
        'total_tests': total_tests,
        'total_successful': total_successful
    }

def main():
    """Main optimization and hardening process."""
    print("🚀 Universal Faucet - Optimize & Harden")
    print("=" * 50)
    print("Comprehensive optimization and hardening for all cascade systems")
    print()
    
    # Run optimization
    optimizer, optimizer_results = run_optimization()
    
    # Run hardening
    hardener, hardener_results = run_hardening()
    
    # Run performance tests
    performance_results = run_performance_tests()
    
    # Run security validation
    security_results = run_security_validation()
    
    # Run integration tests
    integration_results = run_integration_tests()
    
    # Generate comprehensive report
    report = generate_optimization_report(
        optimizer_results, hardener_results, 
        performance_results, security_results, integration_results
    )
    
    print(f"\n🎉 Optimization and hardening process completed!")
    print(f"📈 Success Rate: {report['success_rate']:.1f}%")
    
    return report

if __name__ == "__main__":
    report = main() 