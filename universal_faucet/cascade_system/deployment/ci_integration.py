#!/usr/bin/env python3
"""
Cascade System CI/CD Integration
===============================
Automated testing and validation for continuous integration pipelines.
"""

import asyncio
import json
import sys
import os
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from pathlib import Path
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from simple_real_world_test import SimpleRealWorldTest


@dataclass
class CIResult:
    """CI/CD test result."""
    success: bool
    exit_code: int
    overall_grade: str
    overall_score: float
    critical_failures: int
    warning_failures: int
    test_duration: float
    summary_message: str
    detailed_results: Dict[str, Any]


class CascadeCIIntegration:
    """CI/CD integration for cascade validation system."""
    
    def __init__(self, config_file: str = "cascade_ci_config.json"):
        self.config = self._load_config(config_file)
        self.exit_codes = {
            "SUCCESS": 0,
            "VALIDATION_FAILURE": 1,
            "CRITICAL_FAILURE": 2,
            "SYSTEM_ERROR": 3
        }
    
    def _load_config(self, config_file: str) -> Dict[str, Any]:
        """Load CI configuration."""
        default_config = {
            "thresholds": {
                "min_overall_score": 75.0,
                "max_critical_failures": 1,
                "max_warning_failures": 3,
                "min_success_rate": 0.75,
                "max_test_duration": 30.0
            },
            "reporting": {
                "generate_artifacts": True,
                "save_detailed_results": True,
                "create_summary_report": True,
                "export_metrics": True
            },
            "notifications": {
                "slack_webhook": os.getenv("SLACK_WEBHOOK_URL"),
                "teams_webhook": os.getenv("TEAMS_WEBHOOK_URL"),
                "email_notifications": os.getenv("EMAIL_NOTIFICATIONS", "false").lower() == "true"
            },
            "quality_gates": {
                "enforce_critical_validations": True,
                "require_production_ready": True,
                "block_on_grade_f": True,
                "allow_conditional_pass": False
            }
        }
        
        try:
            if Path(config_file).exists():
                with open(config_file, 'r') as f:
                    user_config = json.load(f)
                    # Merge with defaults
                    for key, value in user_config.items():
                        if isinstance(value, dict) and key in default_config:
                            default_config[key].update(value)
                        else:
                            default_config[key] = value
        except Exception as e:
            print(f"⚠️ Warning: Could not load config file {config_file}: {e}")
            print("📋 Using default configuration")
        
        return default_config
    
    async def run_ci_validation(self) -> CIResult:
        """Run complete CI validation suite."""
        print("🚀 Starting Cascade CI/CD Validation")
        print("=" * 50)
        
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Run test suite
            test_runner = SimpleRealWorldTest()
            await test_runner.run_comprehensive_test()
            
            test_duration = asyncio.get_event_loop().time() - start_time
            
            # Analyze results
            analysis = self._analyze_test_results(test_runner, test_duration)
            
            # Apply quality gates
            gate_result = self._apply_quality_gates(analysis)
            
            # Generate artifacts
            if self.config["reporting"]["generate_artifacts"]:
                await self._generate_ci_artifacts(analysis, test_runner)
            
            # Send notifications
            await self._send_notifications(gate_result)
            
            # Display results
            self._display_ci_results(gate_result)
            
            return gate_result
            
        except Exception as e:
            error_result = CIResult(
                success=False,
                exit_code=self.exit_codes["SYSTEM_ERROR"],
                overall_grade="F",
                overall_score=0.0,
                critical_failures=999,
                warning_failures=999,
                test_duration=asyncio.get_event_loop().time() - start_time,
                summary_message=f"CI system error: {str(e)}",
                detailed_results={"error": str(e)}
            )
            
            await self._send_error_notification(error_result)
            return error_result
    
    def _analyze_test_results(self, test_runner: SimpleRealWorldTest, 
                            test_duration: float) -> Dict[str, Any]:
        """Analyze test results for CI validation."""
        
        # Extract validation results
        all_validation_results = []
        scenario_results = {}
        total_score = 0
        success_count = 0
        
        for result in test_runner.test_results:
            scenario_name = result.scenario.value
            
            if hasattr(result, 'validation_results'):
                all_validation_results.extend(result.validation_results)
            
            scenario_results[scenario_name] = {
                "success": result.success,
                "grade": getattr(result, 'grade', 'F'),
                "score": getattr(result, 'overall_score', 0),
                "duration": result.duration,
                "validation_results": getattr(result, 'validation_results', [])
            }
            
            total_score += getattr(result, 'overall_score', 0)
            if result.success:
                success_count += 1
        
        # Calculate metrics
        overall_score = total_score / len(test_runner.test_results) if test_runner.test_results else 0
        success_rate = success_count / len(test_runner.test_results) if test_runner.test_results else 0
        
        # Count failures by priority
        critical_failures = sum(1 for v in all_validation_results 
                              if v.level.value == "critical" and not v.passed)
        warning_failures = sum(1 for v in all_validation_results 
                             if v.level.value == "warning" and not v.passed)
        
        # Determine overall grade
        if overall_score >= 90:
            overall_grade = "A"
        elif overall_score >= 80:
            overall_grade = "B"
        elif overall_score >= 70:
            overall_grade = "C"
        elif overall_score >= 60:
            overall_grade = "D"
        else:
            overall_grade = "F"
        
        return {
            "overall_score": overall_score,
            "overall_grade": overall_grade,
            "success_rate": success_rate,
            "critical_failures": critical_failures,
            "warning_failures": warning_failures,
            "test_duration": test_duration,
            "scenario_results": scenario_results,
            "total_validations": len(all_validation_results),
            "validation_results": all_validation_results
        }
    
    def _apply_quality_gates(self, analysis: Dict[str, Any]) -> CIResult:
        """Apply quality gates and determine CI result."""
        thresholds = self.config["thresholds"]
        gates = self.config["quality_gates"]
        
        success = True
        exit_code = self.exit_codes["SUCCESS"]
        messages = []
        
        # Check critical failures
        if gates["enforce_critical_validations"] and analysis["critical_failures"] > thresholds["max_critical_failures"]:
            success = False
            exit_code = self.exit_codes["CRITICAL_FAILURE"]
            messages.append(f"❌ Critical failures exceed threshold: {analysis['critical_failures']} > {thresholds['max_critical_failures']}")
        
        # Check overall score
        if analysis["overall_score"] < thresholds["min_overall_score"]:
            success = False
            exit_code = max(exit_code, self.exit_codes["VALIDATION_FAILURE"])
            messages.append(f"❌ Overall score below threshold: {analysis['overall_score']:.1f} < {thresholds['min_overall_score']}")
        
        # Check success rate
        if analysis["success_rate"] < thresholds["min_success_rate"]:
            success = False
            exit_code = max(exit_code, self.exit_codes["VALIDATION_FAILURE"])
            messages.append(f"❌ Success rate below threshold: {analysis['success_rate']:.1%} < {thresholds['min_success_rate']:.1%}")
        
        # Check grade F blocking
        if gates["block_on_grade_f"] and analysis["overall_grade"] == "F":
            success = False
            exit_code = max(exit_code, self.exit_codes["CRITICAL_FAILURE"])
            messages.append(f"❌ Grade F blocks deployment: {analysis['overall_grade']}")
        
        # Check test duration
        if analysis["test_duration"] > thresholds["max_test_duration"]:
            messages.append(f"⚠️ Test duration exceeded: {analysis['test_duration']:.1f}s > {thresholds['max_test_duration']}s")
        
        # Check warning failures
        if analysis["warning_failures"] > thresholds["max_warning_failures"]:
            messages.append(f"⚠️ Warning failures high: {analysis['warning_failures']} > {thresholds['max_warning_failures']}")
        
        # Generate summary message
        if success:
            summary = f"✅ CI validation passed! Grade {analysis['overall_grade']} ({analysis['overall_score']:.1f}/100)"
        else:
            summary = f"❌ CI validation failed! Grade {analysis['overall_grade']} ({analysis['overall_score']:.1f}/100)"
        
        if messages:
            summary += " | " + " | ".join(messages)
        
        return CIResult(
            success=success,
            exit_code=exit_code,
            overall_grade=analysis["overall_grade"],
            overall_score=analysis["overall_score"],
            critical_failures=analysis["critical_failures"],
            warning_failures=analysis["warning_failures"],
            test_duration=analysis["test_duration"],
            summary_message=summary,
            detailed_results=analysis
        )
    
    async def _generate_ci_artifacts(self, analysis: Dict[str, Any], 
                                   test_runner: SimpleRealWorldTest):
        """Generate CI artifacts and reports."""
        if not self.config["reporting"]["generate_artifacts"]:
            return
        
        # Create artifacts directory
        artifacts_dir = Path("ci_artifacts")
        artifacts_dir.mkdir(exist_ok=True)
        
        # Save detailed results
        if self.config["reporting"]["save_detailed_results"]:
            with open(artifacts_dir / "detailed_results.json", 'w') as f:
                json.dump(analysis, f, indent=2, default=str)
        
        # Generate summary report
        if self.config["reporting"]["create_summary_report"]:
            summary_report = self._generate_summary_report(analysis)
            with open(artifacts_dir / "summary_report.md", 'w') as f:
                f.write(summary_report)
        
        # Export metrics
        if self.config["reporting"]["export_metrics"]:
            metrics = {
                "timestamp": asyncio.get_event_loop().time(),
                "overall_score": analysis["overall_score"],
                "overall_grade": analysis["overall_grade"],
                "success_rate": analysis["success_rate"],
                "critical_failures": analysis["critical_failures"],
                "warning_failures": analysis["warning_failures"],
                "test_duration": analysis["test_duration"]
            }
            with open(artifacts_dir / "metrics.json", 'w') as f:
                json.dump(metrics, f, indent=2)
        
        print(f"📁 CI artifacts saved to: {artifacts_dir}")
    
    def _generate_summary_report(self, analysis: Dict[str, Any]) -> str:
        """Generate CI summary report in Markdown format."""
        
        grade_emoji = {"A": "🏆", "B": "🥈", "C": "🥉", "D": "⚠️", "F": "❌"}
        
        report = f"""# 🎯 Cascade CI Validation Report
        
## 📊 Overall Results
- **Grade**: {grade_emoji.get(analysis['overall_grade'], '❓')} {analysis['overall_grade']} ({analysis['overall_score']:.1f}/100)
- **Success Rate**: {analysis['success_rate']:.1%}
- **Test Duration**: {analysis['test_duration']:.1f}s
- **Total Validations**: {analysis['total_validations']}

## 🚨 Issue Summary
- **Critical Failures**: {analysis['critical_failures']}
- **Warning Failures**: {analysis['warning_failures']}

## 📈 Scenario Breakdown
"""
        
        for scenario, result in analysis["scenario_results"].items():
            grade = result["grade"]
            score = result["score"]
            status = "✅ PASS" if result["success"] else "❌ FAIL"
            
            report += f"- **{scenario.replace('_', ' ').title()}**: {status} | Grade {grade} ({score:.1f}/100)\\n"
        
        report += f"""
## 🎯 Quality Gates
- **Overall Score Threshold**: {self.config['thresholds']['min_overall_score']:.1f} ({'✅' if analysis['overall_score'] >= self.config['thresholds']['min_overall_score'] else '❌'})
- **Critical Failures Limit**: {self.config['thresholds']['max_critical_failures']} ({'✅' if analysis['critical_failures'] <= self.config['thresholds']['max_critical_failures'] else '❌'})
- **Success Rate Threshold**: {self.config['thresholds']['min_success_rate']:.1%} ({'✅' if analysis['success_rate'] >= self.config['thresholds']['min_success_rate'] else '❌'})

---
*Generated by Cascade CI Integration System*
"""
        
        return report
    
    async def _send_notifications(self, result: CIResult):
        """Send CI notifications."""
        # Placeholder for notification implementation
        # In real implementation, would integrate with Slack, Teams, email, etc.
        pass
    
    async def _send_error_notification(self, result: CIResult):
        """Send error notification."""
        # Placeholder for error notification implementation
        pass
    
    def _display_ci_results(self, result: CIResult):
        """Display CI results to console."""
        print(f"\\n{result.summary_message}")
        print("=" * 60)
        print(f"📊 Overall Score: {result.overall_score:.1f}/100")
        print(f"🏆 Grade: {result.overall_grade}")
        print(f"🚨 Critical Failures: {result.critical_failures}")
        print(f"⚠️ Warning Failures: {result.warning_failures}")
        print(f"⏱️ Duration: {result.test_duration:.1f}s")
        print(f"🚀 Exit Code: {result.exit_code}")
        
        if result.success:
            print("\\n✅ CI VALIDATION PASSED - READY FOR DEPLOYMENT!")
        else:
            print("\\n❌ CI VALIDATION FAILED - DEPLOYMENT BLOCKED!")


async def main():
    """Run CI validation."""
    ci = CascadeCIIntegration()
    
    # Run validation
    result = await ci.run_ci_validation()
    
    # Exit with appropriate code
    sys.exit(result.exit_code)


if __name__ == "__main__":
    asyncio.run(main())