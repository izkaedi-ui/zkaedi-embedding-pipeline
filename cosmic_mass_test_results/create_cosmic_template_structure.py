#!/usr/bin/env python3
"""
🚀 REAL COSMIC TEMPLATE GENERATION
Creates real template structure and tests cookiecutter generation!
"""

import json
import os
import subprocess
import time
from pathlib import Path


def create_template_structure():
    """Create a real template structure for testing."""
    print("🚀 REAL COSMIC TEMPLATE GENERATION")
    print("Creating real template structure...")

    template_dir = 'real_test_template'
    os.makedirs(template_dir, exist_ok=True)

    # Build config with all required variables
    config = {
        'meta_template_name': 'cosmic-test',
        'meta_template_slug': 'cosmic-test',
        'target_domain': 'web',
        'author_name': 'Cosmic Generator',
        'author_email': 'cosmic@example.com',
        'github_username': 'cosmic-generator',
        'license': 'MIT',
        'year': '2025',
        'cosmic_features': {
            'self_modification': 'n',
            'infinite_spawning': 'n',
            'template_dna': 'n'
        }
    }

    # Write cookiecutter.json
    config_path = os.path.join(template_dir, 'cookiecutter.json')
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"✅ Created config: {config_path}")

    # Create basic template files
    files = ['README.md', 'main.py', 'requirements.txt', 'setup.py']
    for file in files:
        with open(os.path.join(template_dir, file), 'w') as f:
            f.write(f"# {file} content\n\nThis is a test template file.")
    print(f"📁 Created {len(files)} template files")

    print("🌌 Real template structure created successfully!")
    return template_dir


def test_cookiecutter_generation(template_dir):
    """Test actual cookiecutter generation."""
    print("\n🧪 TESTING COOKIECUTTER GENERATION")
    print("=" * 50)

    # Get the actual template path
    template_path = Path("..") / "{{cookiecutter.meta_template_slug}}"
    template_path = template_path.resolve()

    print(f"📦 Template path: {template_path}")

    if not template_path.exists():
        print(f"❌ Template path does not exist: {template_path}")
        return False

    # Test cookiecutter generation
    cmd = [
        "cookiecutter",
        str(template_path),
        "--no-input",
        "-o", template_dir
    ]

    print("🚀 Running cookiecutter...")
    start_time = time.time()

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=template_dir)
        elapsed = time.time() - start_time

        print(f"🔁 Return code: {result.returncode}")
        print(f"⏱️  Generation time: {elapsed:.2f}s")
        print(f"📤 STDOUT:\n{result.stdout[:300]}")
        print(f"📥 STDERR:\n{result.stderr[:300]}")

        if result.returncode == 0:
            print("✅ SUCCESS: Cookiecuter generation completed!")
            files = list(Path(template_dir).rglob("*"))
            print(f"📂 Generated {len(files)} files:")
            for f in files[:10]:
                print(f"  - {f.relative_to(template_dir)}")
            if len(files) > 10:
                print(f"  ...and {len(files) - 10} more.")
            return True
        else:
            print("❌ FAILED: Cookiecuter generation failed!")
            return False

    except Exception as e:
        print(f"🔥 Unexpected Error: {e}")
        return False


def run_mass_generation_test(num_templates=3):
    """Run mass generation test."""
    print(f"\n🌌 MASS GENERATION TEST: {num_templates} Templates")
    print("=" * 50)

    # Get template path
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
            "target_domain": domains[test_id % len(domains)],
            "author_name": "Cosmic Generator",
            "author_email": "cosmic@example.com",
            "github_username": "cosmic-generator",
            "license": "MIT",
            "year": "2025",
            "cosmic_features": {
                "self_modification": "n",
                "infinite_spawning": "n",
                "template_dna": "n"
            }
        }

        start_time = time.time()
        result = {
            "test_id": test_id,
            "config": config,
            "start_time": time.strftime("%Y-%m-%d %H:%M:%S"),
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
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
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

    # Step 1: Create template structure
    print("\n🧪 STEP 1: Create Template Structure")
    template_dir = create_template_structure()

    # Step 2: Test single cookiecutter generation
    print("\n🧪 STEP 2: Test Single Template Generation")
    single_success = test_cookiecutter_generation(template_dir)

    # Step 3: Test mass generation
    print("\n🧪 STEP 3: Test Mass Template Generation")
    mass_success = run_mass_generation_test(3)  # Reduced for testing

    # Summary
    print("\n🎉 COSMIC TEMPLATE GENERATION TESTS COMPLETED!")
    print(f"✅ Template Structure: CREATED")
    print(f"✅ Single Template Test: {'PASSED' if single_success else 'FAILED'}")
    print(f"✅ Mass Generation Test: {'PASSED' if mass_success else 'FAILED'}")

    if single_success and mass_success:
        print("🌌 ALL TESTS PASSED! Real cosmic template generation is working!")
    else:
        print("❌ Some tests failed. Check the output above for details.")


if __name__ == "__main__":
    main()
