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

        # Check for essential files in Level 2 templates
        essential_files = [
            "cookiecutter.json",
            "{{cookiecutter.project_slug}}"
        ]

        missing_files = []
        for file in essential_files:
            if not (template_path / file).exists():
                missing_files.append(file)

        # Check for essential files inside the project slug folder
        project_slug_dir = template_path / "{{cookiecutter.project_slug}}"
        if project_slug_dir.exists():
            project_files = ["README.md", "requirements.txt", "setup.py"]
            for file in project_files:
                if not (project_slug_dir / file).exists():
                    missing_files.append(f"{{{{cookiecutter.project_slug}}}}/{file}")

        if missing_files:
            return False, f"Missing essential files: {missing_files}"

        return True, "Template structure is valid"

    def validate_template_generation(self, template_path):
        """Validate that template can generate a project."""
        template_path = Path(template_path)

        try:
            import tempfile
            import shutil
            
            # Use a temporary directory for clean validation execution
            with tempfile.TemporaryDirectory() as temp_dir:
                import sys
                cmd = [
                    sys.executable,
                    "-m",
                    "cookiecutter",
                    str(template_path),
                    "--no-input",
                    "-o", temp_dir
                ]

                process = subprocess.run(cmd, capture_output=True, text=True)

                if process.returncode == 0:
                    generated_files = list(Path(temp_dir).rglob("*"))
                    if len(generated_files) > 0:
                        return True, f"Generated {len(generated_files)} files successfully"
                    else:
                        return False, "No files were generated"
                else:
                    return False, f"Generation failed: {process.stderr[:150].strip()}"

        except Exception as e:
            return False, f"Validation exception: {str(e)}"

    def validate_template_content(self, template_path):
        """Validate template content quality."""
        template_path = Path(template_path)

        try:
            # Check for common template issues
            issues = []

            # Check for proper variable usage in README
            readme_path = template_path / "{{cookiecutter.project_slug}}" / "README.md"
            if readme_path.exists():
                with open(readme_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if "{{cookiecutter" not in content:
                        issues.append("README missing template variables")

            # Check for proper project structure folder
            project_dir = template_path / "{{cookiecutter.project_slug}}"
            if not project_dir.exists():
                issues.append("Missing project directory structure ({{cookiecutter.project_slug}})")

            if issues:
                return False, f"Content issues: {', '.join(issues)}"
            else:
                return True, "Template content is valid"

        except Exception as e:
            return False, f"Content validation exception: {str(e)}"

    def validate_single_template(self, template_id, template_path, meta_template_slug):
        """Validate a single template's manufactured outputs comprehensively."""
        print(f"🔍 Validating template {template_id:03d}...")

        factory_output_dir = Path(template_path) / meta_template_slug / "cosmic_factory_output"

        validation_result = {
            "template_id": template_id,
            "template_path": str(template_path),
            "meta_template_slug": meta_template_slug,
            "validation_time": datetime.now().isoformat(),
            "structure_valid": True,
            "generation_valid": True,
            "content_valid": True,
            "overall_valid": False,
            "structure_error": None,
            "generation_error": None,
            "content_error": None,
            "validation_time_seconds": 0,
            "manufactured_templates_count": 0,
            "manufactured_templates": []
        }

        start_time = datetime.now()

        if not factory_output_dir.exists():
            validation_result["structure_valid"] = False
            validation_result["structure_error"] = f"Factory output directory does not exist: {factory_output_dir}"
            validation_result["overall_valid"] = False
            self.failed_validations += 1
            self.validation_results.append(validation_result)
            print(f"  ❌ Template {template_id:03d}: NO FACTORY OUTPUTS FOUND at {factory_output_dir}")
            return validation_result

        manufactured_dirs = [d for d in factory_output_dir.iterdir() if d.is_dir()]
        validation_result["manufactured_templates_count"] = len(manufactured_dirs)

        if not manufactured_dirs:
            validation_result["structure_valid"] = False
            validation_result["structure_error"] = "No manufactured templates found inside factory output directory"
            validation_result["overall_valid"] = False
            self.failed_validations += 1
            self.validation_results.append(validation_result)
            print(f"  ❌ Template {template_id:03d}: ZERO MANUFACTURED TEMPLATES")
            return validation_result

        all_ok = True
        errors_structure = []
        errors_generation = []
        errors_content = []

        for m_dir in manufactured_dirs:
            m_name = m_dir.name
            print(f"  ⚙️ Validating manufactured template: {m_name}")

            # Validate structure
            struct_ok, struct_err = self.validate_template_structure(m_dir)
            # Validate generation & content
            gen_ok, gen_err = (True, "")
            content_ok, content_err = (True, "")
            if struct_ok:
                gen_ok, gen_err = self.validate_template_generation(m_dir)
                content_ok, content_err = self.validate_template_content(m_dir)

            validation_result["manufactured_templates"].append({
                "name": m_name,
                "path": str(m_dir),
                "structure_valid": struct_ok,
                "generation_valid": gen_ok,
                "content_valid": content_ok,
                "structure_error": struct_err if not struct_ok else None,
                "generation_error": gen_err if not gen_ok else None,
                "content_error": content_err if not content_ok else None
            })

            if not struct_ok:
                all_ok = False
                errors_structure.append(f"{m_name}: {struct_err}")
            if not gen_ok:
                all_ok = False
                errors_generation.append(f"{m_name}: {gen_err}")
            if not content_ok:
                all_ok = False
                errors_content.append(f"{m_name}: {content_err}")

        validation_result["structure_valid"] = len(errors_structure) == 0
        validation_result["generation_valid"] = len(errors_generation) == 0
        validation_result["content_valid"] = len(errors_content) == 0
        validation_result["overall_valid"] = all_ok

        if errors_structure:
            validation_result["structure_error"] = "; ".join(errors_structure)
        if errors_generation:
            validation_result["generation_error"] = "; ".join(errors_generation)
        if errors_content:
            validation_result["content_error"] = "; ".join(errors_content)

        validation_result["validation_time_seconds"] = (datetime.now() - start_time).total_seconds()

        if all_ok:
            self.successful_validations += 1
            print(f"  ✅ Template {template_id:03d}: ALL {len(manufactured_dirs)} MANUFACTURED TEMPLATES VALID")
        else:
            self.failed_validations += 1
            print(f"  ❌ Template {template_id:03d}: INVALID (some manufactured templates failed)")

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
            meta_template_slug = result["config"].get("meta_template_slug", f"cosmic-project-{template_id:03d}")

            if template_path.exists():
                self.validate_single_template(template_id, template_path, meta_template_slug)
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
