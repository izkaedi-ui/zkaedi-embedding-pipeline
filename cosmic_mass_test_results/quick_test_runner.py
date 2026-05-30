#!/usr/bin/env python3
"""
🌀 COSMIC QUICK TEST RUNNER: 50 Template Test Batch
Quick test runner for cosmic template generation validation!
"""

import json
import random
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import yaml


class CosmicQuickTester:
    """Quick testing system for cosmic template generation."""

    def __init__(self):
        self.test_results = []
        self.successful_generations = 0
        self.failed_generations = 0
        self.total_templates = 50  # Smaller batch for quick testing
        self.base_template_path = Path("../")

        # Test configurations
        self.domains = ["web", "api", "ai", "game", "data"]
        self.languages = ["python", "javascript", "typescript", "rust", "go"]
        self.architectures = ["microservices", "monolith", "serverless", "event_driven"]
        self.recursion_depths = ["3", "4", "5"]
        self.template_engines = ["cookiecutter", "copier"]
        self.generation_strategies = ["fractal", "dna_based"]

    def create_test_config(self, test_id: int) -> Dict[str, Any]:
        """Create a unique test configuration."""
        return {
            "meta_template_name": f"Quick Test Template {test_id}",
            "meta_template_slug": f"quick-test-template-{test_id}",
            "meta_description": f"Quick test template {test_id} for validation",
            "author_name": "Cosmic Recursion Master",
            "author_email": "infinite@cosmic-recursion.dev",
            "github_username": "iDeaKz",
            "target_domain": random.choice(self.domains),
            "recursion_depth": random.choice(self.recursion_depths),
            "template_engine": random.choice(self.template_engines),
            "generation_strategy": random.choice(self.generation_strategies),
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
            "template_categories": ["web_framework", "api_service", "ai_ml_pipeline"],
            "programming_languages": [random.choice(self.languages)],
            "architecture_patterns": [random.choice(self.architectures)],
            "license": "MIT",
            "version": "∞.0.0",
            "year": "2025"
        }

    def generate_template(self, test_id: int, config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a single template with the given configuration."""
        test_dir = Path(f"quick_test_{test_id:03d}")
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
                print(f"✅ Quick Test {test_id:03d}: SUCCESS ({result['generation_time']:.2f}s)")
            else:
                result["error"] = process.stderr
                self.failed_generations += 1
                print(f"❌ Quick Test {test_id:03d}: FAILED - {process.stderr[:100]}")

        except Exception as e:
            result["error"] = str(e)
            result["generation_time"] = time.time() - start_time
            self.failed_generations += 1
            print(f"❌ Quick Test {test_id:03d}: EXCEPTION - {str(e)}")

        return result

    def run_quick_testing(self):
        """Run the quick testing campaign."""
        print("🌀 COSMIC QUICK TESTING: Starting 50 template generation...")
        print(f"📊 Target: {self.total_templates} templates")
        print(f"🎯 Domains: {len(self.domains)}")
        print(f"🔧 Languages: {len(self.languages)}")
        print(f"🏗️ Architectures: {len(self.architectures)}")
        print("=" * 60)

        start_time = time.time()

        for test_id in range(1, self.total_templates + 1):
            config = self.create_test_config(test_id)
            result = self.generate_template(test_id, config)
            self.test_results.append(result)

            # Progress update every 10 tests
            if test_id % 10 == 0:
                elapsed = time.time() - start_time
                success_rate = (self.successful_generations / test_id) * 100
                print(f"📈 Progress: {test_id}/{self.total_templates} ({success_rate:.1f}% success)")
                print(f"⏱️ Elapsed: {elapsed:.1f}s")

        total_time = time.time() - start_time
        self.generate_quick_report(total_time)

    def generate_quick_report(self, total_time: float):
        """Generate quick test report."""
        report = {
            "cosmic_quick_test_report": {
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

        # Save quick report
        with open("cosmic_quick_test_report.yaml", 'w') as f:
            yaml.dump(report, f, default_flow_style=False, indent=2)

        # Save summary
        with open("quick_test_summary.md", 'w') as f:
            f.write(f"""# 🌀 COSMIC QUICK TEST REPORT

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

        print(f"\n🎉 COSMIC QUICK TESTING COMPLETE!")
        print(f"📊 Results: {self.successful_generations}/{self.total_templates} successful")
        print(f"⏱️ Total Time: {total_time:.1f}s")
        print(f"📈 Success Rate: {(self.successful_generations / self.total_templates) * 100:.1f}%")
        print(f"📁 Reports: cosmic_quick_test_report.yaml, quick_test_summary.md")


def main():
    """Execute the cosmic quick testing campaign."""
    tester = CosmicQuickTester()
    tester.run_quick_testing()


if __name__ == "__main__":
    main()
