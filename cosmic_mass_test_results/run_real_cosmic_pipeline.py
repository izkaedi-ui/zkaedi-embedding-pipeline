#!/usr/bin/env python3
"""
🌌 REAL COSMIC PIPELINE: Master Execution Script
Runs the complete real template generation, organization, and validation pipeline!
"""

import subprocess
import sys
from pathlib import Path


def run_real_template_generation(num_templates=50):
    """Run real template generation."""
    print("🚀 STEP 1: REAL TEMPLATE GENERATION")
    print("=" * 50)

    try:
        result = subprocess.run([
            sys.executable, "real_template_generator.py"
        ], capture_output=True, text=True)

        if result.returncode == 0:
            print("✅ Real template generation completed successfully!")
            return True
        else:
            print(f"❌ Real template generation failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ Error running template generation: {str(e)}")
        return False


def run_real_modular_organization():
    """Run real modular organization."""
    print("\n📁 STEP 2: REAL MODULAR ORGANIZATION")
    print("=" * 50)

    try:
        result = subprocess.run([
            sys.executable, "real_modular_organizer.py"
        ], capture_output=True, text=True)

        if result.returncode == 0:
            print("✅ Real modular organization completed successfully!")
            return True
        else:
            print(f"❌ Real modular organization failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ Error running modular organization: {str(e)}")
        return False


def run_real_template_validation():
    """Run real template validation."""
    print("\n🔍 STEP 3: REAL TEMPLATE VALIDATION")
    print("=" * 50)

    try:
        result = subprocess.run([
            sys.executable, "real_template_validator.py"
        ], capture_output=True, text=True)

        if result.returncode == 0:
            print("✅ Real template validation completed successfully!")
            return True
        else:
            print(f"❌ Real template validation failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ Error running template validation: {str(e)}")
        return False


def verify_real_results():
    """Verify that real results were generated."""
    print("\n🌌 STEP 4: VERIFYING REAL RESULTS")
    print("=" * 50)

    # Check for real reports
    real_reports = [
        "real_cosmic_mass_test_report.yaml",
        "real_modular_organization_report.yaml",
        "real_template_validation_report.yaml"
    ]

    all_reports_exist = True
    for report in real_reports:
        if Path(report).exists():
            size = Path(report).stat().st_size
            print(f"✅ {report}: EXISTS ({size} bytes)")
        else:
            print(f"❌ {report}: MISSING")
            all_reports_exist = False

    # Check for organized directories
    organized_dirs = [
        "organized_results/results_by_domain",
        "organized_results/results_by_language",
        "organized_results/results_by_architecture",
        "organized_results/results_by_success",
        "organized_results/results_by_performance"
    ]

    all_dirs_exist = True
    for dir_path in organized_dirs:
        if Path(dir_path).exists():
            file_count = len(list(Path(dir_path).rglob("*")))
            print(f"✅ {dir_path}: EXISTS ({file_count} items)")
        else:
            print(f"❌ {dir_path}: MISSING")
            all_dirs_exist = False

    return all_reports_exist and all_dirs_exist


def main():
    """Execute the complete real cosmic pipeline."""
    print("🌌 REAL COSMIC PIPELINE: COMPLETE EXECUTION")
    print("=" * 60)

    # Step 1: Generate real templates
    if not run_real_template_generation():
        print("❌ Pipeline failed at template generation step!")
        return False

    # Step 2: Organize results
    if not run_real_modular_organization():
        print("❌ Pipeline failed at modular organization step!")
        return False

    # Step 3: Validate templates
    if not run_real_template_validation():
        print("❌ Pipeline failed at template validation step!")
        return False

    # Step 4: Verify results
    if not verify_real_results():
        print("❌ Pipeline failed at results verification step!")
        return False

    print("\n🎉 REAL COSMIC PIPELINE: COMPLETE SUCCESS!")
    print("🌌 All real templates generated, organized, and validated!")
    print("✅ Real infrastructure is now fully operational!")

    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
