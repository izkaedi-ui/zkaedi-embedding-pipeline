#!/usr/bin/env python3
"""
🌌 REAL COSMIC TEMPLATE GENERATOR: Generate Actual Templates
Replaces simulated data with real cookiecutter execution!
"""

import json
import random
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml


class RealCosmicTemplateGenerator:
    """Generate real templates using cookiecutter."""

    def __init__(self, base_template_path=None, output_dir="real_templates"):
        if base_template_path is None:
            # Use absolute path to the cosmic-meta-template-generator directory
            base_template_path = Path(__file__).parent.parent / "cosmic-meta-template-generator"
        self.base_template_path = Path(base_template_path).resolve()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Real template configurations
        self.domains = ["web", "api", "mobile", "desktop", "cli", "library", "service", "microservice"]
        self.languages = ["python", "javascript", "typescript", "go", "rust", "java", "csharp", "php"]
        self.architectures = ["monolithic", "microservices", "serverless", "event-driven", "layered", "mvvm"]

        self.successful_generations = 0
        self.failed_generations = 0
        self.results = []

    def generate_real_template(self, test_id):
        """Generate a real template using cookiecutter."""
        print(f"🚀 Generating REAL template {test_id:03d}...")

        # Create unique test configuration
        config = {
            "meta_template_name": f"cosmic-project-{test_id:03d}",
            "meta_template_slug": f"cosmic-project-{test_id:03d}",
            "meta_description": f"Real cosmic template {test_id}",
            "author_name": "Cosmic Generator",
            "author_email": "cosmic@example.com",
            "github_username": "cosmic-generator",
            "target_domain": random.choice(self.domains),
            "programming_languages": [random.choice(self.languages)],
            "architecture_patterns": [random.choice(self.architectures)],
            "license": "MIT",
            "version": "1.0.0",
            "year": "2025",
            "cosmic_features": {
                "self_modification": "y",
                "infinite_spawning": "y",
                "template_dna": "y",
                "quantum_entanglement": "y",
                "recursive_documentation": "y",
                "meta_testing": "y",
                "cosmic_ci_cd": "y"
            }
        }

        test_dir = (self.output_dir / f"test_{test_id:03d}").resolve()
        test_dir.mkdir(exist_ok=True)

        start_time = time.time()
        result = {
            "test_id": test_id,
            "config": {
                "domain": config["target_domain"],
                "language": config["programming_languages"][0],
                "architecture": config["architecture_patterns"][0],
                "meta_template_name": config["meta_template_name"],
                "meta_template_slug": config["meta_template_slug"]
            },
            "start_time": datetime.now().isoformat(),
            "success": False,
            "error": None,
            "generation_time": 0,
            "template_path": str(test_dir),
            "files_generated": 0
        }

        try:
            cookiecutter_config = {
                "default_context": {
                    "meta_template_name": config["meta_template_name"],
                    "meta_template_slug": config["meta_template_slug"],
                    "meta_description": config["meta_description"],
                    "author_name": config["author_name"],
                    "author_email": config["author_email"],
                    "github_username": config["github_username"],
                    "target_domain": config["target_domain"],
                    "programming_languages": config["programming_languages"],
                    "architecture_patterns": config["architecture_patterns"],
                    "license": config["license"],
                    "version": config["version"],
                    "year": config["year"],
                    "cosmic_features": config["cosmic_features"]
                }
            }

            config_path = (test_dir / "cookiecutter.json").resolve()
            with open(config_path, 'w') as f:
                json.dump(cookiecutter_config, f, indent=2)

            # Run cookiecutter command
            cmd = [
                sys.executable,
                "-m",
                "cookiecutter",
                str(self.base_template_path),
                "--no-input",
                "-o", str(test_dir),
                "--config-file", str(config_path)
            ]

            print(f"  📝 Running: {' '.join([str(c) for c in cmd])}")
            process = subprocess.run(cmd, capture_output=True, text=True, cwd=test_dir)

            result["generation_time"] = time.time() - start_time

            if process.returncode == 0:
                # Count generated files
                generated_files = list(test_dir.rglob("*"))
                result["success"] = True
                result["files_generated"] = len(generated_files)
                self.successful_generations += 1
                print(f"  ✅ SUCCESS: {len(generated_files)} files generated in {result['generation_time']:.2f}s")
                
                # Invoke the manufactured template factory (Level 3 -> Level 2)
                factory_script = test_dir / config["meta_template_slug"] / "cosmic_template_factory.py"
                if factory_script.exists():
                    print(f"  🏭 Invoking CosmicTemplateFactory: {factory_script}")
                    factory_process = subprocess.run(
                        [sys.executable, "cosmic_template_factory.py"],
                        capture_output=True,
                        text=True,
                        cwd=str(factory_script.parent)
                    )
                    if factory_process.returncode == 0:
                        print(f"  ✨ Manufactured Level 2 templates inside {factory_script.parent}/cosmic_factory_output")
                    else:
                        print(f"  ❌ Factory execution failed: {factory_process.stderr[:200]}")
                        result["success"] = False
                        result["error"] = f"Factory execution failed: {factory_process.stderr}"
                        self.successful_generations -= 1
                        self.failed_generations += 1
                else:
                    print(f"  ❌ Factory script not found: {factory_script}")
                    result["success"] = False
                    result["error"] = "Factory script not found"
                    self.successful_generations -= 1
                    self.failed_generations += 1
            else:
                result["error"] = process.stderr
                self.failed_generations += 1
                print(f"  ❌ FAILED: {process.stderr[:100]}")

        except Exception as e:
            result["error"] = str(e)
            result["generation_time"] = time.time() - start_time
            self.failed_generations += 1
            print(f"  ❌ EXCEPTION: {str(e)}")

        self.results.append(result)
        return result

    def run_real_mass_test(self, num_templates=50):
        """Run real mass testing with actual template generation."""
        print(f"🌌 REAL COSMIC MASS TESTING: {num_templates} Templates")
        print("=" * 60)

        for test_id in range(1, num_templates + 1):
            self.generate_real_template(test_id)

            if test_id % 10 == 0:
                print(f"📊 Progress: {test_id}/{num_templates} ({(test_id/num_templates)*100:.1f}%)")

        self.generate_real_report()

    def generate_real_report(self):
        """Generate comprehensive report of real testing."""
        print("\n📊 GENERATING REAL TEST REPORT...")

        report = {
            "real_cosmic_mass_test_report": {
                "test_metadata": {
                    "total_tests": len(self.results),
                    "successful_generations": self.successful_generations,
                    "failed_generations": self.failed_generations,
                    "success_rate": (self.successful_generations / len(self.results)) * 100 if self.results else 0,
                    "total_generation_time": sum(r["generation_time"] for r in self.results),
                    "average_generation_time": sum(r["generation_time"] for r in self.results) / len(self.results) if self.results else 0,
                    "timestamp": datetime.now().isoformat()
                },
                "real_cosmic_signatures": self.results
            }
        }

        with open("real_cosmic_mass_test_report.yaml", 'w') as f:
            yaml.dump(report, f, default_flow_style=False, indent=2)

        print(f"✅ Real test report generated: real_cosmic_mass_test_report.yaml")
        print(f"📊 Success Rate: {(self.successful_generations / len(self.results)) * 100:.1f}%")


def main():
    """Execute real cosmic template generation."""
    generator = RealCosmicTemplateGenerator()
    generator.run_real_mass_test(50)  # Start with 50 real templates


if __name__ == "__main__":
    main()
