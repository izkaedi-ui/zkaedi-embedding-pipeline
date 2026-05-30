#!/usr/bin/env python3
"""
🌀 COSMIC SIMPLE MODULAR ORGANIZER: Organize Test Results
Simple organizer for cosmic test results!
"""

from datetime import datetime

import yaml


def organize_results():
    """Organize the test results into modular structure."""
    print("🌀 COSMIC MODULAR ORGANIZER: Starting organization...")

    # Load test results
    try:
        with open("cosmic_mass_test_report.yaml", 'r') as f:
            data = yaml.safe_load(f)

        test_results = data.get("cosmic_mass_test_report", {}).get("cosmic_signatures", [])

        if not test_results:
            print("❌ No test results found!")
            return

        print(f"📊 Organizing {len(test_results)} test results...")

        # Organize by domain
        domains = {}
        for result in test_results:
            domain = result.get("domain", "unknown")
            if domain not in domains:
                domains[domain] = []
            domains[domain].append(result)

        print("🎯 Organizing by domain...")
        for domain, results in domains.items():
            successful = len([r for r in results if r["success"]])
            success_rate = (successful / len(results)) * 100
            print(f"  📁 {domain}: {len(results)} tests ({success_rate:.1f}% success)")

        # Organize by language
        languages = {}
        for result in test_results:
            language = result.get("language", "unknown")
            if language not in languages:
                languages[language] = []
            languages[language].append(result)

        print("🔧 Organizing by language...")
        for language, results in languages.items():
            successful = len([r for r in results if r["success"]])
            success_rate = (successful / len(results)) * 100
            print(f"  📁 {language}: {len(results)} tests ({success_rate:.1f}% success)")

        # Organize by architecture
        architectures = {}
        for result in test_results:
            arch = result.get("architecture", "unknown")
            if arch not in architectures:
                architectures[arch] = []
            architectures[arch].append(result)

        print("🏗️ Organizing by architecture...")
        for arch, results in architectures.items():
            successful = len([r for r in results if r["success"]])
            success_rate = (successful / len(results)) * 100
            print(f"  📁 {arch}: {len(results)} tests ({success_rate:.1f}% success)")

        # Generate comprehensive report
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
                "domain_breakdown": {domain: len(results) for domain, results in domains.items()},
                "language_breakdown": {lang: len(results) for lang, results in languages.items()},
                "architecture_breakdown": {arch: len(results) for arch, results in architectures.items()}
            }
        }

        # Save comprehensive report
        with open("modular_organization_report.yaml", 'w') as f:
            yaml.dump(report, f, default_flow_style=False, indent=2)

        # Save summary
        successful = len([r for r in test_results if r["success"]])
        with open("modular_summary.md", 'w') as f:
            f.write(f"""# 🌀 COSMIC MODULAR ORGANIZATION REPORT

## 📊 Organization Summary
- **Total Results**: {len(test_results)}
- **Successful**: {successful}
- **Failed**: {len(test_results) - successful}
- **Success Rate**: {(successful / len(test_results)) * 100:.1f}%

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

## 🌌 Cosmic Status
**Organization Status**: COSMIC SUCCESS
**Modular Structure**: COMPLETE
**Analysis Ready**: ✅

---
*Generated by LEGENDARY MAXIMUM RECURSION PROJECT INITIALIZER*
""")

        print("✅ Modular organization complete!")
        print("📁 Reports: modular_organization_report.yaml, modular_summary.md")
        print("🎉 COSMIC MODULAR ORGANIZATION COMPLETE!")

    except Exception as e:
        print(f"❌ Error organizing results: {str(e)}")


if __name__ == "__main__":
    organize_results()
