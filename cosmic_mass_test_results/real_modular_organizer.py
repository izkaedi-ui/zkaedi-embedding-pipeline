#!/usr/bin/env python3
"""
🌌 REAL MODULAR ORGANIZER: Populate Directories with Actual Results
Organizes real template results into modular folder structure!
"""

import shutil
from datetime import datetime
from pathlib import Path

import yaml


class RealModularOrganizer:
    """Organize real template results into modular structure."""

    def __init__(self, results_dir="real_templates", output_dir="organized_results"):
        self.results_dir = Path(results_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Create modular directories
        self.create_modular_directories()

    def create_modular_directories(self):
        """Create all modular organization directories."""
        directories = [
            "results_by_domain",
            "results_by_language",
            "results_by_architecture",
            "results_by_success",
            "results_by_performance"
        ]

        for directory in directories:
            (self.output_dir / directory).mkdir(exist_ok=True)
            print(f"📁 Created: {directory}")

    def organize_by_domain(self, test_results):
        """Organize results by domain with actual files."""
        print("🌐 ORGANIZING BY DOMAIN...")
        domain_dir = self.output_dir / "results_by_domain"

        domains = {}
        for result in test_results:
            domain = result["config"]["domain"]
            if domain not in domains:
                domains[domain] = []
            domains[domain].append(result)

        for domain, results in domains.items():
            domain_path = domain_dir / domain
            domain_path.mkdir(exist_ok=True)

            # Copy actual template files
            for result in results:
                if result["success"]:
                    source_path = Path(result["template_path"])
                    if source_path.exists():
                        # Copy the entire template directory
                        dest_path = domain_path / f"template_{result['test_id']:03d}"
                        if dest_path.exists():
                            shutil.rmtree(dest_path)
                        shutil.copytree(source_path, dest_path)
                        print(f"  📋 Copied template {result['test_id']:03d} to {domain}")

            # Create domain summary
            summary = {
                "domain": domain,
                "total_tests": len(results),
                "successful": len([r for r in results if r["success"]]),
                "failed": len([r for r in results if not r["success"]]),
                "success_rate": (len([r for r in results if r["success"]]) / len(results)) * 100,
                "average_time": sum(r["generation_time"] for r in results if r["success"]) / len([r for r in results if r["success"]]) if any(r["success"] for r in results) else 0,
                "results": results
            }

            with open(domain_path / f"{domain}_summary.yaml", 'w') as f:
                yaml.dump(summary, f, default_flow_style=False, indent=2)

            print(f"  📁 {domain}: {len(results)} tests ({summary['success_rate']:.1f}% success)")

    def organize_by_language(self, test_results):
        """Organize results by programming language."""
        print("💻 ORGANIZING BY LANGUAGE...")
        language_dir = self.output_dir / "results_by_language"

        languages = {}
        for result in test_results:
            language = result["config"]["language"]
            if language not in languages:
                languages[language] = []
            languages[language].append(result)

        for language, results in languages.items():
            language_path = language_dir / language
            language_path.mkdir(exist_ok=True)

            # Copy actual template files
            for result in results:
                if result["success"]:
                    source_path = Path(result["template_path"])
                    if source_path.exists():
                        dest_path = language_path / f"template_{result['test_id']:03d}"
                        if dest_path.exists():
                            shutil.rmtree(dest_path)
                        shutil.copytree(source_path, dest_path)

            # Create language summary
            summary = {
                "language": language,
                "total_tests": len(results),
                "successful": len([r for r in results if r["success"]]),
                "failed": len([r for r in results if not r["success"]]),
                "success_rate": (len([r for r in results if r["success"]]) / len(results)) * 100,
                "average_time": sum(r["generation_time"] for r in results if r["success"]) / len([r for r in results if r["success"]]) if any(r["success"] for r in results) else 0,
                "results": results
            }

            with open(language_path / f"{language}_summary.yaml", 'w') as f:
                yaml.dump(summary, f, default_flow_style=False, indent=2)

            print(f"  💻 {language}: {len(results)} tests ({summary['success_rate']:.1f}% success)")

    def organize_by_architecture(self, test_results):
        """Organize results by architecture pattern."""
        print("🏗️ ORGANIZING BY ARCHITECTURE...")
        architecture_dir = self.output_dir / "results_by_architecture"

        architectures = {}
        for result in test_results:
            architecture = result["config"]["architecture"]
            if architecture not in architectures:
                architectures[architecture] = []
            architectures[architecture].append(result)

        for architecture, results in architectures.items():
            architecture_path = architecture_dir / architecture
            architecture_path.mkdir(exist_ok=True)

            # Copy actual template files
            for result in results:
                if result["success"]:
                    source_path = Path(result["template_path"])
                    if source_path.exists():
                        dest_path = architecture_path / f"template_{result['test_id']:03d}"
                        if dest_path.exists():
                            shutil.rmtree(dest_path)
                        shutil.copytree(source_path, dest_path)

            # Create architecture summary
            summary = {
                "architecture": architecture,
                "total_tests": len(results),
                "successful": len([r for r in results if r["success"]]),
                "failed": len([r for r in results if not r["success"]]),
                "success_rate": (len([r for r in results if r["success"]]) / len(results)) * 100,
                "average_time": sum(r["generation_time"] for r in results if r["success"]) / len([r for r in results if r["success"]]) if any(r["success"] for r in results) else 0,
                "results": results
            }

            with open(architecture_path / f"{architecture}_summary.yaml", 'w') as f:
                yaml.dump(summary, f, default_flow_style=False, indent=2)

            print(f"  🏗️ {architecture}: {len(results)} tests ({summary['success_rate']:.1f}% success)")

    def organize_by_success(self, test_results):
        """Organize results by success/failure status."""
        print("✅ ORGANIZING BY SUCCESS STATUS...")
        success_dir = self.output_dir / "results_by_success"

        successful_results = [r for r in test_results if r["success"]]
        failed_results = [r for r in test_results if not r["success"]]

        # Organize successful templates
        successful_path = success_dir / "successful"
        successful_path.mkdir(exist_ok=True)

        for result in successful_results:
            source_path = Path(result["template_path"])
            if source_path.exists():
                dest_path = successful_path / f"template_{result['test_id']:03d}"
                if dest_path.exists():
                    shutil.rmtree(dest_path)
                shutil.copytree(source_path, dest_path)

        # Organize failed templates (just metadata)
        failed_path = success_dir / "failed"
        failed_path.mkdir(exist_ok=True)

        with open(failed_path / "failed_summary.yaml", 'w') as f:
            yaml.dump(failed_results, f, default_flow_style=False, indent=2)

        print(f"  ✅ Successful: {len(successful_results)} templates")
        print(f"  ❌ Failed: {len(failed_results)} templates")

    def organize_by_performance(self, test_results):
        """Organize results by performance characteristics."""
        print("⚡ ORGANIZING BY PERFORMANCE...")
        performance_dir = self.output_dir / "results_by_performance"

        # Categorize by generation time
        fast_results = [r for r in test_results if r["success"] and r["generation_time"] < 2.0]
        medium_results = [r for r in test_results if r["success"] and 2.0 <= r["generation_time"] < 5.0]
        slow_results = [r for r in test_results if r["success"] and r["generation_time"] >= 5.0]

        # Organize fast templates
        fast_path = performance_dir / "fast"
        fast_path.mkdir(exist_ok=True)

        for result in fast_results:
            source_path = Path(result["template_path"])
            if source_path.exists():
                dest_path = fast_path / f"template_{result['test_id']:03d}"
                if dest_path.exists():
                    shutil.rmtree(dest_path)
                shutil.copytree(source_path, dest_path)

        # Organize medium templates
        medium_path = performance_dir / "medium"
        medium_path.mkdir(exist_ok=True)

        for result in medium_results:
            source_path = Path(result["template_path"])
            if source_path.exists():
                dest_path = medium_path / f"template_{result['test_id']:03d}"
                if dest_path.exists():
                    shutil.rmtree(dest_path)
                shutil.copytree(source_path, dest_path)

        # Organize slow templates
        slow_path = performance_dir / "slow"
        slow_path.mkdir(exist_ok=True)

        for result in slow_results:
            source_path = Path(result["template_path"])
            if source_path.exists():
                dest_path = slow_path / f"template_{result['test_id']:03d}"
                if dest_path.exists():
                    shutil.rmtree(dest_path)
                shutil.copytree(source_path, dest_path)

        print(f"  ⚡ Fast (<2s): {len(fast_results)} templates")
        print(f"  ⚡ Medium (2-5s): {len(medium_results)} templates")
        print(f"  ⚡ Slow (>5s): {len(slow_results)} templates")

    def organize_all_results(self, test_results):
        """Organize all results using all categorization methods."""
        print("🌌 REAL MODULAR ORGANIZATION STARTING...")
        print("=" * 60)

        self.organize_by_domain(test_results)
        self.organize_by_language(test_results)
        self.organize_by_architecture(test_results)
        self.organize_by_success(test_results)
        self.organize_by_performance(test_results)

        self.generate_organization_report(test_results)

    def generate_organization_report(self, test_results):
        """Generate comprehensive organization report."""
        print("\n📊 GENERATING REAL ORGANIZATION REPORT...")

        successful_results = [r for r in test_results if r["success"]]
        failed_results = [r for r in test_results if not r["success"]]

        # Calculate breakdowns
        domain_breakdown = {}
        language_breakdown = {}
        architecture_breakdown = {}

        for result in test_results:
            domain = result["config"]["domain"]
            language = result["config"]["language"]
            architecture = result["config"]["architecture"]

            domain_breakdown[domain] = domain_breakdown.get(domain, 0) + 1
            language_breakdown[language] = language_breakdown.get(language, 0) + 1
            architecture_breakdown[architecture] = architecture_breakdown.get(architecture, 0) + 1

        report = {
            "real_cosmic_modular_organization_report": {
                "organization_metadata": {
                    "total_results": len(test_results),
                    "successful_results": len(successful_results),
                    "failed_results": len(failed_results),
                    "success_rate": (len(successful_results) / len(test_results)) * 100 if test_results else 0,
                    "timestamp": datetime.now().isoformat()
                },
                "domain_breakdown": domain_breakdown,
                "language_breakdown": language_breakdown,
                "architecture_breakdown": architecture_breakdown,
                "organized_results": test_results
            }
        }

        with open("real_modular_organization_report.yaml", 'w') as f:
            yaml.dump(report, f, default_flow_style=False, indent=2)

        print(f"✅ Real organization report generated: real_modular_organization_report.yaml")
        print(f"📊 Success Rate: {(len(successful_results) / len(test_results)) * 100:.1f}%")


def main():
    """Execute real modular organization."""
    # Load real test results
    try:
        with open("real_cosmic_mass_test_report.yaml", 'r') as f:
            data = yaml.safe_load(f)

        test_results = data.get("real_cosmic_mass_test_report", {}).get("real_cosmic_signatures", [])

        if not test_results:
            print("❌ No real test results found! Run real_template_generator.py first.")
            return

        organizer = RealModularOrganizer()
        organizer.organize_all_results(test_results)

    except FileNotFoundError:
        print("❌ real_cosmic_mass_test_report.yaml not found! Run real_template_generator.py first.")


if __name__ == "__main__":
    main()
