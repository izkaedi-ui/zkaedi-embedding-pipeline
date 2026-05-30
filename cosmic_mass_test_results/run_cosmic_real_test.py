#!/usr/bin/env python3
"""
🛠️ REAL COSMIC TEMPLATE GENERATION TEST
Tests actual cookiecutter template generation with real files!
"""

import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path


def run_real_template_test():
    """Run real cosmic template generation test."""
    print("🛠️ REAL COSMIC TEMPLATE GENERATION")
    print("=" * 60)

    # Resolve the template path - use the actual template directory
    template_path = Path("..") / "{{cookiecutter.meta_template_slug}}"
    template_path = template_path.resolve()

    print(f"📦 Template path: {template_path}")

    if not template_path.exists():
        print(f"❌ Template path does not exist: {template_path}")
        return False

    # Create the test config directory
    test_dir = Path("real_test_template")
    test_dir.mkdir(exist_ok=True)

    # Define the config data
    config = {
        "meta_template_name": "cosmic-test",
        "meta_template_slug": "cosmic-test",
        "meta_template_description": "Real cosmic test template",
        "architecture": "microservices",
        "domain": "web",
        "language": "python"
    }

    # Write config file
    config_path = test_dir / "cookiecutter.json"
    try:
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)
        print(f"🧪 Created config: {config_path}")
    except Exception as e:
        print(f"❌ Failed to write config: {e}")
        return False

    # Build the cookiecutter command
    cmd = [
        "cookiecutter",
        str(template_path),
        "--no-input",
        "-o", str(test_dir)
    ]

    print("🚀 Running cookiecutter generation...")
    start_time = time.time()

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=test_dir)
        elapsed = time.time() - start_time

        # Show results
        print(f"\n🔁 Return code: {result.returncode}")
        print(f"📤 STDOUT:\n{result.stdout[:500]}")
        print(f"📥 STDERR:\n{result.stderr[:500]}")

        if result.returncode == 0:
            print(f"✅ SUCCESS: Template generated in {elapsed:.2f}s")
            files = list(test_dir.rglob("*"))
            print(f"📂 Generated {len(files)} files:")
            for f in files[:10]:  # Show only first 10 files
                print(f"  - {f.relative_to(test_dir)}")
            if len(files) > 10:
                print(f"  ...and {len(files) - 10} more.")
            return True
        else:
            print(f"❌ FAILED: {result.stderr.strip()[:300]}")
            return False

    except Exception as e:
        print(f"🔥 Unexpected Error: {e}")
        return False


def run_real_mass_generation(num_templates=5):
    """Run real mass template generation."""
    print(f"🌌 REAL COSMIC MASS GENERATION: {num_templates} Templates")
    print("=" * 60)

    # Resolve the template path
    template_path = Path("..") / "{{cookiecutter.meta_template_slug}}"
    template_path = template_path.resolve()

    if not template_path.exists():
        print(f"❌ Template path does not exist: {template_path}")
        return False

    # Create output directory
    output_dir = Path("real_templates")
    output_dir.mkdir(exist_ok=True)

    # Template configurations
    domains = ["web", "api", "mobile", "desktop", "cli", "library", "service", "microservice"]
    languages = ["python", "javascript", "typescript", "go", "rust", "java", "csharp", "php"]
    architectures = ["monolithic", "microservices", "serverless", "event-driven", "layered", "mvvm"]

    results = []
    successful = 0
    failed = 0

    for test_id in range(1, num_templates + 1):
        print(f"🚀 Generating template {test_id:03d}...")

        test_dir = output_dir / f"test_{test_id:03d}"
        test_dir.mkdir(exist_ok=True)

        # Create unique config
        config = {
            "meta_template_name": f"cosmic-project-{test_id:03d}",
            "meta_template_slug": f"cosmic-project-{test_id:03d}",
            "meta_template_description": f"Real cosmic template {test_id}",
            "architecture": architectures[test_id % len(architectures)],
            "domain": domains[test_id % len(domains)],
            "language": languages[test_id % len(languages)]
        }

        start_time = time.time()
        result = {
            "test_id": test_id,
            "config": config,
            "start_time": datetime.now().isoformat(),
            "success": False,
            "error": None,
            "generation_time": 0,
            "template_path": str(test_dir),
            "files_generated": 0
        }

        try:
            # Create cookiecutter.json
            config_path = test_dir / "cookiecutter.json"
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2)

            # Run cookiecutter
            cmd = ["cookiecutter", str(template_path), "--no-input", "-o", str(test_dir)]
            process = subprocess.run(cmd, capture_output=True, text=True, cwd=test_dir)

            result["generation_time"] = time.time() - start_time

            if process.returncode == 0:
                # Count generated files
                generated_files = list(test_dir.rglob("*"))
                result["success"] = True
                result["files_generated"] = len(generated_files)
                successful += 1
                print(f"  ✅ SUCCESS: {len(generated_files)} files in {result['generation_time']:.2f}s")
            else:
                result["error"] = process.stderr
                failed += 1
                print(f"  ❌ FAILED: {process.stderr[:100]}")

        except Exception as e:
            result["error"] = str(e)
            result["generation_time"] = time.time() - start_time
            failed += 1
            print(f"  ❌ EXCEPTION: {str(e)}")

        results.append(result)

        if test_id % 2 == 0:
            print(f"📊 Progress: {test_id}/{num_templates} ({(test_id/num_templates)*100:.1f}%)")

    # Generate report
    print("\n📊 GENERATING REAL TEST REPORT...")
    report = {
        "real_cosmic_mass_test_report": {
            "test_metadata": {
                "total_tests": len(results),
                "successful_generations": successful,
                "failed_generations": failed,
                "success_rate": (successful / len(results)) * 100 if results else 0,
                "total_generation_time": sum(r["generation_time"] for r in results),
                "average_generation_time": sum(r["generation_time"] for r in results) / len(results) if results else 0,
                "timestamp": datetime.now().isoformat()
            },
            "real_cosmic_signatures": results
        }
    }

    try:
        with open("real_cosmic_mass_test_report.yaml", 'w') as f:
            import yaml
            yaml.dump(report, f, default_flow_style=False, indent=2)

        print(f"✅ Real test report generated: real_cosmic_mass_test_report.yaml")
        print(f"📊 Success Rate: {(successful / len(results)) * 100:.1f}%" if results else "No results")
        print(f"✅ Successful: {successful}")
        print(f"❌ Failed: {failed}")

        return successful > 0
    except Exception as e:
        print(f"❌ Failed to generate report: {e}")
        return False


def main():
    """Execute cosmic template generation tests."""
    print("🌌 COSMIC TEMPLATE GENERATION TESTS")
    print("=" * 60)

    # Test 1: Single template generation
    print("\n🧪 TEST 1: Single Template Generation")
    single_success = run_real_template_test()

    # Test 2: Mass template generation (smaller number for testing)
    print("\n🌌 TEST 2: Mass Template Generation")
    mass_success = run_real_mass_generation(3)  # Reduced for testing

    # Summary
    print("\n🎉 COSMIC TEMPLATE GENERATION TESTS COMPLETED!")
    print(f"✅ Single Template Test: {'PASSED' if single_success else 'FAILED'}")
    print(f"✅ Mass Generation Test: {'PASSED' if mass_success else 'FAILED'}")

    if single_success and mass_success:
        print("🌌 ALL TESTS PASSED! Real cosmic template generation is working!")
    else:
        print("❌ Some tests failed. Check the output above for details.")


if __name__ == "__main__":
    main()
