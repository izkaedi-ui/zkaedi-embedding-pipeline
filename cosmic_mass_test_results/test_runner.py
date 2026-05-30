#!/usr/bin/env python3
"""
🌀 COSMIC TEST RUNNER: Simple Template Generation
Quick test runner for cosmic template generation validation!
"""

import json
import random
import subprocess
import time
from datetime import datetime
from pathlib import Path

import yaml


class CosmicTestRunner:
    """Simple testing system for cosmic template generation."""

    def __init__(self):
        self.test_results = []
        self.successful_generations = 0
        self.failed_generations = 0
        self.total_templates = 10  # Small batch for testing
        self.base_template_path = Path("../")

        # Test configurations
        self.domains = ["web", "api", "ai"]
        self.languages = ["python", "javascript", "typescript"]
        self.architectures = ["microservices", "monolith", "serverless"]

    def create_test_config(self, test_id: int) -> dict:
        """Create a unique test configuration."""
        return {
            "meta_template_name": f"Test Template {test_id}",
            "meta_template_slug": f"test-template-{test_id}",
            "meta_description": f"Test template {test_id} for validation",
            "author_name": "Cosmic Recursion Master",
            "author_email": "infinite@cosmic-recursion.dev",
            "github_username": "iDeaKz",
            "target_domain": random.choice(self.domains),
            "recursion_depth": "3",
            "template_engine": "cookiecutter",
            "generation_strategy": "fractal",
            "deployment_targets": ["github"],
            "cosmic_features": {
                "self_modification": "y",
                "infinite_spawning": "y",
                "template_dna": "y",
                "quantum_entanglement": "y",
                "recursive_documentation": "y",
                "meta_testing": "y",
                "cosmic_ci_cd": "y"
            },
            "template_categories": ["web_framework", "api_service"],
            "programming_languages": [random.choice(self.languages)],
            "architecture_patterns": [random.choice(self.architectures)],
            "license": "MIT",
            "version": "∞.0.0",
            "year": "2025"
        }

    def generate_template(self, test_id: int, config: dict) -> dict:
        """Generate a single template with the given configuration."""
        test_dir = Path(f"test_{test_id:03d}")
        test_dir.mkdir(exist_ok=True)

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
            # Create temporary cookiecutter.json for this test
            temp_config_path = test_dir / "cookiecutter.json"
            with open(temp_config_path, 'w') as f:
                json.dump(config, f, indent=2)

            # Run cookiecutter generation
            cmd = ["cookiecutter", str(self.base_template_path), "--no-input", "-o", str(test_dir)]
            process = subprocess.run(cmd, capture_output=True, text=True, cwd=test_dir)

            result["generation_time"] = time.time() - start_time

            if process.returncode == 0:
                result["success"] = True
                result["files_generated"] = len(list(test_dir.rglob("*")))
                self.successful_generations += 1
                print(f"✅ Test {test_id:03d}: SUCCESS ({result['generation_time']:.2f}s)")
            else:
                result["error"] = process.stderr
                self.failed_generations += 1
                print(f"❌ Test {test_id:03d}: FAILED - {process.stderr[:100]}")

        except Exception as e:
            result["error"] = str(e)
            result["generation_time"] = time.time() - start_time
            self.failed_generations += 1
            print(f"❌ Test {test_id:03d}: EXCEPTION - {str(e)}")

        return result

    def run_testing(self):
        """Run the testing campaign."""
        print("🌀 COSMIC TESTING: Starting 10 template generation...")
        print(f"📊 Target: {self.total_templates} templates")
        print("=" * 50)

        start_time = time.time()

        for test_id in range(1, self.total_templates + 1):
            config = self.create_test_config(test_id)
            result = self.generate_template(test_id, config)
            self.test_results.append(result)

            # Progress update every 5 tests
            if test_id % 5 == 0:
                elapsed = time.time() - start_time
                success_rate = (self.successful_generations / test_id) * 100
                print(f"📈 Progress: {test_id}/{self.total_templates} ({success_rate:.1f}% success)")

        total_time = time.time() - start_time
        self.generate_report(total_time)

    def generate_report(self, total_time: float):
        """Generate test report."""
        report = {
            "cosmic_test_report": {
                "test_timestamp": datetime.now().isoformat(),
                "total_templates": self.total_templates,
                "successful_generations": self.successful_generations,
                "failed_generations": self.failed_generations,
                "success_rate": (self.successful_generations / self.total_templates) * 100,
                "total_time_seconds": total_time,
                "average_time_per_template": total_time / self.total_templates,
                "cosmic_signatures": [
                    {
                        "test_id": r["test_id"],
                        "template_slug": r["config"]["meta_template_slug"],
                        "domain": r["config"]["target_domain"],
                        "language": r["config"]["programming_languages"][0],
                        "architecture": r["config"]["architecture_patterns"][0],
                        "success": r["success"],
                        "generation_time": r["generation_time"]
                    }
                    for r in self.test_results
                ]
            }
        }

        # Save report
        with open("cosmic_test_report.yaml", 'w') as f:
            yaml.dump(report, f, default_flow_style=False, indent=2)

        # Save summary
        with open("test_summary.md", 'w') as f:
            f.write(f"""# 🌀 COSMIC TEST REPORT

## 📊 Test Summary
- **Total Templates**: {self.total_templates}
- **Successful**: {self.successful_generations}
- **Failed**: {self.failed_generations}
- **Success Rate**: {(self.successful_generations / self.total_templates) * 100:.1f}%
- **Total Time**: {total_time:.1f}s
- **Average Time**: {total_time / self.total_templates:.2f}s per template

## 🌌 Cosmic Status
**Status**: {'COSMIC SUCCESS' if self.successful_generations > self.failed_generations else 'COSMIC FAILURE'}
**Power Level**: {self.successful_generations * 10}
**DNA Integrity**: {(self.successful_generations / self.total_templates) * 100:.1f}%

---
*Generated by LEGENDARY MAXIMUM RECURSION PROJECT INITIALIZER*
""")

        print(f"\n🎉 COSMIC TESTING COMPLETE!")
        print(f"📊 Results: {self.successful_generations}/{self.total_templates} successful")
        print(f"⏱️ Total Time: {total_time:.1f}s")
        print(f"📈 Success Rate: {(self.successful_generations / self.total_templates) * 100:.1f}%")
        print(f"📁 Reports: cosmic_test_report.yaml, test_summary.md")


def main():
    """Execute the cosmic testing campaign."""
    tester = CosmicTestRunner()
    tester.run_testing()


if __name__ == "__main__":
    main()
