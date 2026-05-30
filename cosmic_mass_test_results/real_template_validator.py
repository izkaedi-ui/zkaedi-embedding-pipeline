#!/usr/bin/env python3
"""
🌌 REAL TEMPLATE VALIDATOR: Validate Actual Generated Templates
Validates real templates using the existing framework!
"""

import os
import subprocess
from datetime import datetime
from pathlib import Path

import yaml


class RealTemplateValidator:
    """Validate real generated templates."""

    def __init__(self, templates_dir="real_templates"):
        self.templates_dir = Path(templates_dir)
        self.validation_results = []
        self.successful_validations = 0
        self.failed_validations = 0

    def validate_template_structure(self, template_path):
        """Validate basic template structure."""
        template_path = Path(template_path)

        if not template_path.exists():
            return False, "Template directory does not exist"

        # Check for essential files
        essential_files = [
            "README.md",
            "requirements.txt",
            "setup.py",
            "{{cookiecutter.project_slug}}"
        ]

        missing_files = []
        for file in essential_files:
            if not (template_path / file).exists():
                missing_files.append(file)

        if missing_files:
            return False, f"Missing essential files: {missing_files}"

        return True, "Template structure is valid"

    def validate_template_generation(self, template_path):
        """Validate that template can generate a project."""
        template_path = Path(template_path)

        try:
            # Create test output directory
            test_output = Path("test_validation_output")
            test_output.mkdir(exist_ok=True)

            # Test cookiecutter generation
            cmd = [
                "cookiecutter",
                str(template_path),
                "--no-input",
                "-o", str(test_output)
            ]

            process = subprocess.run(cmd, capture_output=True, text=True)

            if process.returncode == 0:
                # Check if project was generated
                generated_files = list(test_output.rglob("*"))
                if len(generated_files) > 0:
                    return True, f"Generated {len(generated_files)} files successfully"
                else:
                    return False, "No files were generated"
            else:
                return False, f"Generation failed: {process.stderr[:100]}"

        except Exception as e:
            return False, f"Validation exception: {str(e)}"

    def validate_template_content(self, template_path):
        """Validate template content quality."""
        template_path = Path(template_path)

        try:
            # Check for common template issues
            issues = []

            # Check for proper variable usage
            readme_path = template_path / "README.md"
            if readme_path.exists():
                with open(readme_path, 'r') as f:
                    content = f.read()
                    if "{{cookiecutter" not in content:
                        issues.append("README missing template variables")

            # Check for proper project structure
            project_dir = template_path / "{{cookiecutter.project_slug}}"
            if not project_dir.exists():
                issues.append("Missing project directory structure")

            if issues:
                return False, f"Content issues: {', '.join(issues)}"
            else:
                return True, "Template content is valid"

        except Exception as e:
            return False, f"Content validation exception: {str(e)}"

    def validate_single_template(self, template_id, template_path):
        """Validate a single template comprehensively."""
        print(f"🔍 Validating template {template_id:03d}...")

        validation_result = {
            "template_id": template_id,
            "template_path": str(template_path),
            "validation_time": datetime.now().isoformat(),
            "structure_valid": False,
            "generation_valid": False,
            "content_valid": False,
            "overall_valid": False,
            "structure_error": None,
            "generation_error": None,
            "content_error": None,
            "validation_time_seconds": 0
        }

        start_time = datetime.now()

        # Validate structure
        structure_valid, structure_error = self.validate_template_structure(template_path)
        validation_result["structure_valid"] = structure_valid
        validation_result["structure_error"] = structure_error

        if structure_valid:
            # Validate generation
            generation_valid, generation_error = self.validate_template_generation(template_path)
            validation_result["generation_valid"] = generation_valid
            validation_result["generation_error"] = generation_error

            # Validate content
            content_valid, content_error = self.validate_template_content(template_path)
            validation_result["content_valid"] = content_valid
            validation_result["content_error"] = content_error

        # Overall validation
        validation_result["overall_valid"] = (
            validation_result["structure_valid"] and
            validation_result["generation_valid"] and
            validation_result["content_valid"]
        )

        validation_result["validation_time_seconds"] = (datetime.now() - start_time).total_seconds()

        if validation_result["overall_valid"]:
            self.successful_validations += 1
            print(f"  ✅ Template {template_id:03d}: VALID")
        else:
            self.failed_validations += 1
            print(f"  ❌ Template {template_id:03d}: INVALID")
            if validation_result["structure_error"]:
                print(f"    Structure: {validation_result['structure_error']}")
            if validation_result["generation_error"]:
                print(f"    Generation: {validation_result['generation_error']}")
            if validation_result["content_error"]:
                print(f"    Content: {validation_result['content_error']}")

        self.validation_results.append(validation_result)
        return validation_result

    def validate_all_templates(self, test_results):
        """Validate all generated templates."""
        print("🌌 REAL TEMPLATE VALIDATION STARTING...")
        print("=" * 60)

        successful_templates = [r for r in test_results if r["success"]]

        print(f"📊 Validating {len(successful_templates)} successful templates...")

        for result in successful_templates:
            template_id = result["test_id"]
            template_path = Path(result["template_path"])

            if template_path.exists():
                self.validate_single_template(template_id, template_path)
            else:
                print(f"  ❌ Template {template_id:03d}: PATH NOT FOUND")
                self.failed_validations += 1

        self.generate_validation_report(test_results)

    def generate_validation_report(self, test_results):
        """Generate comprehensive validation report."""
        print("\n📊 GENERATING REAL VALIDATION REPORT...")

        successful_templates = [r for r in test_results if r["success"]]

        validation_summary = {
            "real_template_validation_report": {
                "validation_metadata": {
                    "total_templates": len(successful_templates),
                    "successful_validations": self.successful_validations,
                    "failed_validations": self.failed_validations,
                    "validation_success_rate": (self.successful_validations / len(successful_templates)) * 100 if successful_templates else 0,
                    "timestamp": datetime.now().isoformat()
                },
                "validation_breakdown": {
                    "structure_valid": len([r for r in self.validation_results if r["structure_valid"]]),
                    "generation_valid": len([r for r in self.validation_results if r["generation_valid"]]),
                    "content_valid": len([r for r in self.validation_results if r["content_valid"]]),
                    "overall_valid": len([r for r in self.validation_results if r["overall_valid"]])
                },
                "validation_results": self.validation_results
            }
        }

        with open("real_template_validation_report.yaml", 'w') as f:
            yaml.dump(validation_summary, f, default_flow_style=False, indent=2)

        print(f"✅ Real validation report generated: real_template_validation_report.yaml")
        print(f"📊 Validation Success Rate: {(self.successful_validations / len(successful_templates)) * 100:.1f}%" if successful_templates else "No templates to validate")


def main():
    """Execute real template validation."""
    # Load real test results
    try:
        with open("real_cosmic_mass_test_report.yaml", 'r') as f:
            data = yaml.safe_load(f)

        test_results = data.get("real_cosmic_mass_test_report", {}).get("real_cosmic_signatures", [])

        if not test_results:
            print("❌ No real test results found! Run real_template_generator.py first.")
            return

        validator = RealTemplateValidator()
        validator.validate_all_templates(test_results)

    except FileNotFoundError:
        print("❌ real_cosmic_mass_test_report.yaml not found! Run real_template_generator.py first.")


if __name__ == "__main__":
    main()
