#!/usr/bin/env python3
"""
🌀 COSMIC MODULAR ORGANIZER: Organize 300 test results
Organizes test results into modular folders for analysis!
"""

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import yaml


class CosmicModularOrganizer:
    """Organizes cosmic test results into modular structure."""

    def __init__(self, results_dir: str = "."):
        self.results_dir = Path(results_dir)
        self.organized_results = {}

    def load_test_results(self) -> Dict[str, Any]:
        """Load the test results from the mass testing."""
        report_path = self.results_dir / "cosmic_mass_test_report.yaml"

        if not report_path.exists():
            print("❌ No test results found. Run mass_test_generator.py first!")
            return {}

        with open(report_path, 'r') as f:
            return yaml.safe_load(f)

    def organize_by_domain(self, test_results: List[Dict]) -> None:
        """Organize results by target domain."""
        print("🎯 Organizing by domain...")

        domain_dir = self.results_dir / "results_by_domain"
        domain_dir.mkdir(exist_ok=True)

        domains = {}
        for result in test_results:
            domain = result["domain"]
            if domain not in domains:
                domains[domain] = []
            domains[domain].append(result)

        for domain, results in domains.items():
            domain_path = domain_dir / domain
            domain_path.mkdir(exist_ok=True)

            # Save domain summary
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

    def organize_by_language(self, test_results: List[Dict]) -> None:
        """Organize results by programming language."""
        print("🔧 Organizing by language...")

        language_dir = self.results_dir / "results_by_language"
        language_dir.mkdir(exist_ok=True)

        languages = {}
        for result in test_results:
            language = result["language"]
            if language not in languages:
                languages[language] = []
            languages[language].append(result)

        for language, results in languages.items():
            language_path = language_dir / language
            language_path.mkdir(exist_ok=True)

            # Save language summary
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

            print(f"  📁 {language}: {len(results)} tests ({summary['success_rate']:.1f}% success)")

    def organize_by_architecture(self, test_results: List[Dict]) -> None:
        """Organize results by architecture pattern."""
        print("🏗️ Organizing by architecture...")

        arch_dir = self.results_dir / "results_by_architecture"
        arch_dir.mkdir(exist_ok=True)

        architectures = {}
        for result in test_results:
            arch = result["architecture"]
            if arch not in architectures:
                architectures[arch] = []
            architectures[arch].append(result)

        for arch, results in architectures.items():
            arch_path = arch_dir / arch
            arch_path.mkdir(exist_ok=True)

            # Save architecture summary
            summary = {
                "architecture": arch,
                "total_tests": len(results),
                "successful": len([r for r in results if r["success"]]),
                "failed": len([r for r in results if not r["success"]]),
                "success_rate": (len([r for r in results if r["success"]]) / len(results)) * 100,
                "average_time": sum(r["generation_time"] for r in results if r["success"]) / len([r for r in results if r["success"]]) if any(r["success"] for r in results) else 0,
                "results": results
            }

            with open(arch_path / f"{arch}_summary.yaml", 'w') as f:
                yaml.dump(summary, f, default_flow_style=False, indent=2)

            print(f"  📁 {arch}: {len(results)} tests ({summary['success_rate']:.1f}% success)")

    def organize_by_success(self, test_results: List[Dict]) -> None:
        """Organize results by success/failure status."""
        print("✅ Organizing by success status...")

        success_dir = self.results_dir / "results_by_success"
        success_dir.mkdir(exist_ok=True)

        successful = [r for r in test_results if r["success"]]
        failed = [r for r in test_results if not r["success"]]

        # Save successful results
        if successful:
            successful_path = success_dir / "successful"
            successful_path.mkdir(exist_ok=True)

            summary = {
                "status": "successful",
                "total_tests": len(successful),
                "average_time": sum(r["generation_time"] for r in successful) / len(successful),
                "fastest": min(r["generation_time"] for r in successful),
                "slowest": max(r["generation_time"] for r in successful),
                "results": successful
            }

            with open(successful_path / "successful_summary.yaml", 'w') as f:
                yaml.dump(summary, f, default_flow_style=False, indent=2)

            print(f"  📁 successful: {len(successful)} tests")

        # Save failed results
        if failed:
            failed_path = success_dir / "failed"
            failed_path.mkdir(exist_ok=True)

            summary = {
                "status": "failed",
                "total_tests": len(failed),
                "error_types": {},
                "results": failed
            }

            # Count error types
            for result in failed:
                error_type = result.get("error", "unknown")[:50]
                summary["error_types"][error_type] = summary["error_types"].get(error_type, 0) + 1

            with open(failed_path / "failed_summary.yaml", 'w') as f:
                yaml.dump(summary, f, default_flow_style=False, indent=2)

            print(f"  📁 failed: {len(failed)} tests")

    def organize_by_performance(self, test_results: List[Dict]) -> None:
        """Organize results by performance metrics."""
        print("⚡ Organizing by performance...")

        perf_dir = self.results_dir / "results_by_performance"
        perf_dir.mkdir(exist_ok=True)

        successful = [r for r in test_results if r["success"]]
        if not successful:
            print("  ❌ No successful tests to organize by performance")
            return

        # Performance categories
        times = [r["generation_time"] for r in successful]
        avg_time = sum(times) / len(times)

        fast = [r for r in successful if r["generation_time"] < avg_time]
        slow = [r for r in successful if r["generation_time"] >= avg_time]

        # Save fast results
        if fast:
            fast_path = perf_dir / "fast"
            fast_path.mkdir(exist_ok=True)

            summary = {
                "category": "fast",
                "threshold": avg_time,
                "total_tests": len(fast),
                "average_time": sum(r["generation_time"] for r in fast) / len(fast),
                "results": fast
            }

            with open(fast_path / "fast_summary.yaml", 'w') as f:
                yaml.dump(summary, f, default_flow_style=False, indent=2)

            print(f"  📁 fast: {len(fast)} tests (< {avg_time:.2f}s)")

        # Save slow results
        if slow:
            slow_path = perf_dir / "slow"
            slow_path.mkdir(exist_ok=True)

            summary = {
                "category": "slow",
                "threshold": avg_time,
                "total_tests": len(slow),
                "average_time": sum(r["generation_time"] for r in slow) / len(slow),
                "results": slow
            }

            with open(slow_path / "slow_summary.yaml", 'w') as f:
                yaml.dump(summary, f, default_flow_style=False, indent=2)

            print(f"  📁 slow: {len(slow)} tests (>= {avg_time:.2f}s)")

    def generate_modular_report(self, test_results: List[Dict]) -> None:
        """Generate comprehensive modular organization report."""
        print("📊 Generating modular organization report...")

        report = {
            "cosmic_modular_organization_report": {
                "organization_timestamp": datetime.now().isoformat(),
                "total_results": len(test_results),
                "successful_results": len([r for r in test_results if r["success"]]),
                "failed_results": len([r for r in test_results if not r["success"]]),
                "organization_structure": {
                    "by_domain": "results_by_domain/",
                    "by_language": "results_by_language/",
                    "by_architecture": "results_by_architecture/",
                    "by_success": "results_by_success/",
                    "by_performance": "results_by_performance/"
                },
                "domain_breakdown": {},
                "language_breakdown": {},
                "architecture_breakdown": {},
                "performance_metrics": {
                    "average_generation_time": sum(r["generation_time"] for r in test_results if r["success"]) / len([r for r in test_results if r["success"]]) if any(r["success"] for r in test_results) else 0,
                    "fastest_generation": min(r["generation_time"] for r in test_results if r["success"]) if any(r["success"] for r in test_results) else 0,
                    "slowest_generation": max(r["generation_time"] for r in test_results if r["success"]) if any(r["success"] for r in test_results) else 0
                }
            }
        }

        # Calculate breakdowns
        domains = {}
        languages = {}
        architectures = {}

        for result in test_results:
            domain = result["domain"]
            language = result["language"]
            arch = result["architecture"]

            domains[domain] = domains.get(domain, 0) + 1
            languages[language] = languages.get(language, 0) + 1
            architectures[arch] = architectures.get(arch, 0) + 1

        report["cosmic_modular_organization_report"]["domain_breakdown"] = domains
        report["cosmic_modular_organization_report"]["language_breakdown"] = languages
        report["cosmic_modular_organization_report"]["architecture_breakdown"] = architectures

        # Save comprehensive report
        with open(self.results_dir / "modular_organization_report.yaml", 'w') as f:
            yaml.dump(report, f, default_flow_style=False, indent=2)

        # Save summary markdown
        with open(self.results_dir / "modular_summary.md", 'w') as f:
            f.write(f"""# 🌀 COSMIC MODULAR ORGANIZATION REPORT

## 📊 Organization Summary
- **Total Results**: {len(test_results)}
- **Successful**: {len([r for r in test_results if r['success']])}
- **Failed**: {len([r for r in test_results if not r['success']])}
- **Success Rate**: {(len([r for r in test_results if r['success']]) / len(test_results)) * 100:.1f}%

## 🎯 Organization Structure
- **By Domain**: `results_by_domain/`
- **By Language**: `results_by_language/`
- **By Architecture**: `results_by_architecture/`
- **By Success**: `results_by_success/`
- **By Performance**: `results_by_performance/`

## 📈 Domain Breakdown
{chr(10).join(f"- **{domain}**: {count} tests" for domain, count in domains.items())}

## 🔧 Language Breakdown
{chr(10).join(f"- **{lang}**: {count} tests" for lang, count in languages.items())}

## 🏗️ Architecture Breakdown
{chr(10).join(f"- **{arch}**: {count} tests" for arch, count in architectures.items())}

## ⚡ Performance Metrics
- **Average Generation Time**: {sum(r['generation_time'] for r in test_results if r['success']) / len([r for r in test_results if r['success']]):.2f}s
- **Fastest Generation**: {min(r['generation_time'] for r in test_results if r['success']):.2f}s
- **Slowest Generation**: {max(r['generation_time'] for r in test_results if r['success']):.2f}s

## 🌌 Cosmic Status
**Organization Status**: COSMIC SUCCESS
**Modular Structure**: COMPLETE
**Analysis Ready**: ✅

---
*Generated by LEGENDARY MAXIMUM RECURSION PROJECT INITIALIZER*
""")

        print("✅ Modular organization complete!")
        print("📁 Reports: modular_organization_report.yaml, modular_summary.md")

    def organize_all(self):
        """Execute complete modular organization."""
        print("🌀 COSMIC MODULAR ORGANIZER: Starting organization...")

        # Load test results
        data = self.load_test_results()
        if not data:
            return

        test_results = data.get("cosmic_mass_test_report", {}).get("cosmic_signatures", [])

        if not test_results:
            print("❌ No test results found in the report!")
            return

        print(f"📊 Organizing {len(test_results)} test results...")

        # Organize by different criteria
        self.organize_by_domain(test_results)
        self.organize_by_language(test_results)
        self.organize_by_architecture(test_results)
        self.organize_by_success(test_results)
        self.organize_by_performance(test_results)

        # Generate comprehensive report
        self.generate_modular_report(test_results)

        print("🎉 COSMIC MODULAR ORGANIZATION COMPLETE!")


def main():
    """Execute the cosmic modular organization."""
    organizer = CosmicModularOrganizer()
    organizer.organize_all()


if __name__ == "__main__":
    main()
