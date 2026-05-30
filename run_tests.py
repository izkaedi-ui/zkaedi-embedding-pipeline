#!/usr/bin/env python3
"""
Quantum Audio Processing System - Test Runner
============================================

Comprehensive test runner for the quantum audio processing system.
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List


def run_command(cmd: List[str], description: str) -> bool:
    """Run a command and return success status."""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*60}")
    
    start_time = time.time()
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        duration = time.time() - start_time
        
        print(f"✅ {description} completed successfully in {duration:.2f}s")
        if result.stdout:
            print("Output:")
            print(result.stdout)
        return True
        
    except subprocess.CalledProcessError as e:
        duration = time.time() - start_time
        print(f"❌ {description} failed after {duration:.2f}s")
        print(f"Exit code: {e.returncode}")
        if e.stdout:
            print("Stdout:")
            print(e.stdout)
        if e.stderr:
            print("Stderr:")
            print(e.stderr)
        return False


def run_linting() -> bool:
    """Run code linting checks."""
    print("\n🔍 Running Code Quality Checks...")
    
    # Run isort
    if not run_command(["isort", "--check-only", "."], "Import sorting check"):
        print("💡 Run 'isort .' to fix import sorting")
        return False
    
    # Run black
    if not run_command(["black", "--check", "."], "Code formatting check"):
        print("💡 Run 'black .' to fix code formatting")
        return False
    
    # Run flake8
    if not run_command(["flake8", "."], "Code style check"):
        return False
    
    # Run mypy (if available)
    try:
        run_command(["mypy", "."], "Type checking")
    except FileNotFoundError:
        print("⚠️  mypy not found, skipping type checking")
    
    return True


def run_unit_tests(test_pattern: str = None, coverage: bool = True) -> bool:
    """Run unit tests."""
    print("\n🧪 Running Unit Tests...")
    
    cmd = ["python", "-m", "pytest", "tests/", "-v"]
    
    if test_pattern:
        cmd.extend(["-k", test_pattern])
    
    if coverage:
        cmd.extend([
            "--cov=.",
            "--cov-report=html",
            "--cov-report=term-missing",
            "--cov-fail-under=80"
        ])
    
    return run_command(cmd, "Unit tests with coverage")


def run_integration_tests() -> bool:
    """Run integration tests."""
    print("\n🔗 Running Integration Tests...")
    
    cmd = [
        "python", "-m", "pytest", 
        "tests/test_integration.py", 
        "-v", "--tb=short"
    ]
    
    return run_command(cmd, "Integration tests")


def run_performance_tests() -> bool:
    """Run performance benchmarks."""
    print("\n⚡ Running Performance Tests...")
    
    cmd = [
        "python", "-m", "pytest", 
        "tests/test_performance.py", 
        "--benchmark-only", "-v"
    ]
    
    return run_command(cmd, "Performance benchmarks")


def run_specific_component_tests(component: str) -> bool:
    """Run tests for a specific component."""
    print(f"\n🎯 Running {component} Tests...")
    
    test_file = f"tests/test_{component}.py"
    if not Path(test_file).exists():
        print(f"❌ Test file not found: {test_file}")
        return False
    
    cmd = ["python", "-m", "pytest", test_file, "-v"]
    return run_command(cmd, f"{component} tests")


def run_example_scripts() -> bool:
    """Run example scripts to verify functionality."""
    print("\n📝 Running Example Scripts...")
    
    examples = [
        "embedding_pipeline.py",
        "async_audio_analyzers.py", 
        "error_healing_framework.py",
        "quantum_audio_service.py",
        "quantum_feature_store.py"
    ]
    
    success = True
    for example in examples:
        if Path(example).exists():
            print(f"\nRunning example: {example}")
            try:
                result = subprocess.run(
                    ["python", example], 
                    capture_output=True, 
                    text=True, 
                    timeout=30
                )
                if result.returncode == 0:
                    print(f"✅ {example} completed successfully")
                else:
                    print(f"❌ {example} failed")
                    success = False
            except subprocess.TimeoutExpired:
                print(f"⏰ {example} timed out")
                success = False
            except Exception as e:
                print(f"❌ {example} error: {e}")
                success = False
    
    return success


def generate_test_report(results: Dict[str, bool]) -> None:
    """Generate a test report."""
    print("\n" + "="*60)
    print("📊 TEST SUMMARY REPORT")
    print("="*60)
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    failed_tests = total_tests - passed_tests
    
    print(f"Total Tests: {total_tests}")
    print(f"Passed: {passed_tests} ✅")
    print(f"Failed: {failed_tests} ❌")
    print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
    
    if failed_tests > 0:
        print("\nFailed Tests:")
        for test_name, success in results.items():
            if not success:
                print(f"  ❌ {test_name}")
    
    print("\n" + "="*60)


def main():
    """Main test runner function."""
    parser = argparse.ArgumentParser(
        description="Quantum Audio Processing System Test Runner"
    )
    
    parser.add_argument(
        "--lint-only",
        action="store_true",
        help="Run only linting checks"
    )
    
    parser.add_argument(
        "--unit-only", 
        action="store_true",
        help="Run only unit tests"
    )
    
    parser.add_argument(
        "--integration-only",
        action="store_true", 
        help="Run only integration tests"
    )
    
    parser.add_argument(
        "--performance-only",
        action="store_true",
        help="Run only performance tests"
    )
    
    parser.add_argument(
        "--component",
        type=str,
        help="Run tests for specific component (embedding_pipeline, async_audio_analyzers, etc.)"
    )
    
    parser.add_argument(
        "--test-pattern",
        type=str,
        help="Run tests matching pattern"
    )
    
    parser.add_argument(
        "--no-coverage",
        action="store_true",
        help="Skip coverage reporting"
    )
    
    parser.add_argument(
        "--examples",
        action="store_true",
        help="Run example scripts"
    )
    
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all tests and checks"
    )
    
    args = parser.parse_args()
    
    print("🎵 Quantum Audio Processing System - Test Runner")
    print("="*60)
    
    results = {}
    
    # Determine what to run
    if args.lint_only:
        results["Linting"] = run_linting()
    elif args.unit_only:
        results["Unit Tests"] = run_unit_tests(
            args.test_pattern, 
            not args.no_coverage
        )
    elif args.integration_only:
        results["Integration Tests"] = run_integration_tests()
    elif args.performance_only:
        results["Performance Tests"] = run_performance_tests()
    elif args.component:
        results[f"{args.component} Tests"] = run_specific_component_tests(
            args.component
        )
    elif args.examples:
        results["Example Scripts"] = run_example_scripts()
    elif args.all or len(sys.argv) == 1:
        # Run everything
        results["Linting"] = run_linting()
        results["Unit Tests"] = run_unit_tests(
            args.test_pattern, 
            not args.no_coverage
        )
        results["Integration Tests"] = run_integration_tests()
        results["Performance Tests"] = run_performance_tests()
        results["Example Scripts"] = run_example_scripts()
    else:
        parser.print_help()
        return
    
    # Generate report
    generate_test_report(results)
    
    # Exit with appropriate code
    if all(results.values()):
        print("\n🎉 All tests passed!")
        sys.exit(0)
    else:
        print("\n💥 Some tests failed!")
        sys.exit(1)


if __name__ == "__main__":
    main() 