#!/usr/bin/env python3
"""
Cascade System Benchmarking Tool
================================
Advanced benchmarking and performance tracking for the cascade validation system.
"""

import asyncio
import json
import time
import statistics
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from pathlib import Path
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from simple_real_world_test import SimpleRealWorldTest


@dataclass
class BenchmarkResult:
    """Benchmark execution result."""
    timestamp: float
    total_duration: float
    scenario_results: Dict[str, Dict[str, Any]]
    overall_grade: str
    overall_score: float
    success_rate: float
    performance_metrics: Dict[str, float]


class CascadeBenchmark:
    """Advanced benchmarking system for cascade validation."""
    
    def __init__(self, benchmark_file: str = "cascade_benchmarks.json"):
        self.benchmark_file = benchmark_file
        self.benchmark_history = self._load_benchmark_history()
    
    def _load_benchmark_history(self) -> List[Dict[str, Any]]:
        """Load historical benchmark data."""
        try:
            if Path(self.benchmark_file).exists():
                with open(self.benchmark_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return []
    
    def _save_benchmark_history(self):
        """Save benchmark history to file."""
        with open(self.benchmark_file, 'w') as f:
            json.dump(self.benchmark_history, f, indent=2, default=str)
    
    async def run_benchmark_suite(self, iterations: int = 5) -> Dict[str, Any]:
        """Run comprehensive benchmark suite with multiple iterations."""
        print(f"🚀 Starting Cascade Benchmark Suite ({iterations} iterations)")
        print("=" * 60)
        
        results = []
        total_start = time.time()
        
        for i in range(iterations):
            print(f"\n🔄 Iteration {i + 1}/{iterations}")
            print("-" * 30)
            
            iteration_start = time.time()
            test_runner = SimpleRealWorldTest()
            
            # Run the test suite
            await test_runner.run_comprehensive_test()
            
            # Extract performance metrics
            result = self._extract_benchmark_metrics(test_runner, iteration_start)
            results.append(result)
            
            print(f"   ⏱️ Duration: {result.total_duration:.2f}s")
            print(f"   📊 Grade: {result.overall_grade} ({result.overall_score:.1f}/100)")
            print(f"   ✅ Success Rate: {result.success_rate:.1%}")
        
        total_duration = time.time() - total_start
        
        # Analyze results
        benchmark_analysis = self._analyze_benchmark_results(results, total_duration)
        
        # Save to history
        self.benchmark_history.append(benchmark_analysis)
        self._save_benchmark_history()
        
        # Display results
        self._display_benchmark_results(benchmark_analysis)
        
        return benchmark_analysis
    
    def _extract_benchmark_metrics(self, test_runner: SimpleRealWorldTest, 
                                  iteration_start: float) -> BenchmarkResult:
        """Extract metrics from test run."""
        duration = time.time() - iteration_start
        
        scenario_results = {}
        total_score = 0
        success_count = 0
        
        for result in test_runner.test_results:
            scenario_name = result.scenario.value
            scenario_results[scenario_name] = {
                "success": result.success,
                "grade": getattr(result, 'grade', 'F'),
                "score": getattr(result, 'overall_score', 0),
                "duration": result.duration,
                "validation_count": len(getattr(result, 'validation_results', []))
            }
            
            total_score += getattr(result, 'overall_score', 0)
            if result.success:
                success_count += 1
        
        # Calculate performance metrics
        avg_score = total_score / len(test_runner.test_results) if test_runner.test_results else 0
        success_rate = success_count / len(test_runner.test_results) if test_runner.test_results else 0
        
        # Overall grade based on average score
        if avg_score >= 90:
            overall_grade = "A"
        elif avg_score >= 80:
            overall_grade = "B"
        elif avg_score >= 70:
            overall_grade = "C"
        elif avg_score >= 60:
            overall_grade = "D"
        else:
            overall_grade = "F"
        
        return BenchmarkResult(
            timestamp=time.time(),
            total_duration=duration,
            scenario_results=scenario_results,
            overall_grade=overall_grade,
            overall_score=avg_score,
            success_rate=success_rate,
            performance_metrics={
                "avg_scenario_duration": statistics.mean([r["duration"] for r in scenario_results.values()]),
                "min_scenario_duration": min([r["duration"] for r in scenario_results.values()]),
                "max_scenario_duration": max([r["duration"] for r in scenario_results.values()]),
                "total_validations": sum([r["validation_count"] for r in scenario_results.values()])
            }
        )
    
    def _analyze_benchmark_results(self, results: List[BenchmarkResult], 
                                  total_duration: float) -> Dict[str, Any]:
        """Analyze benchmark results and generate statistics."""
        durations = [r.total_duration for r in results]
        scores = [r.overall_score for r in results]
        success_rates = [r.success_rate for r in results]
        
        # Grade distribution
        grade_counts = {}
        for result in results:
            grade_counts[result.overall_grade] = grade_counts.get(result.overall_grade, 0) + 1
        
        # Scenario performance consistency
        scenario_consistency = {}
        all_scenarios = set()
        for result in results:
            all_scenarios.update(result.scenario_results.keys())
        
        for scenario in all_scenarios:
            scenario_scores = []
            for result in results:
                if scenario in result.scenario_results:
                    scenario_scores.append(result.scenario_results[scenario]["score"])
            
            if scenario_scores:
                scenario_consistency[scenario] = {
                    "avg_score": statistics.mean(scenario_scores),
                    "std_dev": statistics.stdev(scenario_scores) if len(scenario_scores) > 1 else 0,
                    "min_score": min(scenario_scores),
                    "max_score": max(scenario_scores),
                    "consistency_rating": "HIGH" if (statistics.stdev(scenario_scores) if len(scenario_scores) > 1 else 0) < 5 else "MEDIUM" if (statistics.stdev(scenario_scores) if len(scenario_scores) > 1 else 0) < 15 else "LOW"
                }
        
        return {
            "benchmark_id": f"cascade_benchmark_{int(time.time())}",
            "timestamp": time.time(),
            "iterations": len(results),
            "total_benchmark_duration": total_duration,
            "performance_statistics": {
                "avg_duration": statistics.mean(durations),
                "min_duration": min(durations),
                "max_duration": max(durations),
                "duration_std_dev": statistics.stdev(durations) if len(durations) > 1 else 0,
                "avg_score": statistics.mean(scores),
                "min_score": min(scores),
                "max_score": max(scores),
                "score_std_dev": statistics.stdev(scores) if len(scores) > 1 else 0,
                "avg_success_rate": statistics.mean(success_rates),
                "min_success_rate": min(success_rates),
                "max_success_rate": max(success_rates)
            },
            "grade_distribution": grade_counts,
            "scenario_consistency": scenario_consistency,
            "quality_metrics": {
                "performance_stability": "HIGH" if statistics.stdev(durations) < 1.0 else "MEDIUM" if statistics.stdev(durations) < 2.0 else "LOW",
                "score_consistency": "HIGH" if statistics.stdev(scores) < 5.0 else "MEDIUM" if statistics.stdev(scores) < 15.0 else "LOW",
                "overall_reliability": statistics.mean(success_rates),
                "benchmark_confidence": "HIGH" if len(results) >= 5 and statistics.mean(scores) >= 80 else "MEDIUM" if len(results) >= 3 else "LOW"
            },
            "recommendations": self._generate_benchmark_recommendations(results, scenario_consistency)
        }
    
    def _generate_benchmark_recommendations(self, results: List[BenchmarkResult], 
                                          scenario_consistency: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on benchmark results."""
        recommendations = []
        
        avg_score = statistics.mean([r.overall_score for r in results])
        avg_success_rate = statistics.mean([r.success_rate for r in results])
        
        # Performance recommendations
        if avg_score >= 85:
            recommendations.append("✅ Excellent performance! System ready for production deployment.")
        elif avg_score >= 75:
            recommendations.append("🟡 Good performance with minor optimizations recommended.")
        else:
            recommendations.append("🔴 Performance improvements required before production.")
        
        # Consistency recommendations
        durations = [r.total_duration for r in results]
        if statistics.stdev(durations) > 2.0:
            recommendations.append("⚠️ High duration variance detected - investigate performance bottlenecks.")
        
        # Scenario-specific recommendations
        for scenario, metrics in scenario_consistency.items():
            if metrics["consistency_rating"] == "LOW":
                recommendations.append(f"🔧 {scenario} shows low consistency - review implementation stability.")
            elif metrics["avg_score"] < 70:
                recommendations.append(f"📈 {scenario} needs performance improvements (avg: {metrics['avg_score']:.1f}/100).")
        
        # Success rate recommendations
        if avg_success_rate < 0.8:
            recommendations.append("🎯 Focus on improving overall success rate (currently {:.1%}).".format(avg_success_rate))
        
        return recommendations
    
    def _display_benchmark_results(self, analysis: Dict[str, Any]):
        """Display comprehensive benchmark results."""
        print(f"\n🎯 BENCHMARK ANALYSIS COMPLETE")
        print("=" * 60)
        
        stats = analysis["performance_statistics"]
        print(f"📊 Performance Summary:")
        print(f"   Average Duration: {stats['avg_duration']:.2f}s (±{stats['duration_std_dev']:.2f}s)")
        print(f"   Average Score: {stats['avg_score']:.1f}/100 (±{stats['score_std_dev']:.1f})")
        print(f"   Average Success Rate: {stats['avg_success_rate']:.1%}")
        
        print(f"\n🏆 Grade Distribution:")
        for grade, count in analysis["grade_distribution"].items():
            percentage = (count / analysis["iterations"]) * 100
            print(f"   Grade {grade}: {count}/{analysis['iterations']} ({percentage:.1f}%)")
        
        print(f"\n📈 Quality Metrics:")
        quality = analysis["quality_metrics"]
        print(f"   Performance Stability: {quality['performance_stability']}")
        print(f"   Score Consistency: {quality['score_consistency']}")
        print(f"   Overall Reliability: {quality['overall_reliability']:.1%}")
        print(f"   Benchmark Confidence: {quality['benchmark_confidence']}")
        
        print(f"\n🎯 Recommendations:")
        for rec in analysis["recommendations"]:
            print(f"   {rec}")
        
        print(f"\n💾 Benchmark saved as: {analysis['benchmark_id']}")
    
    def generate_trend_analysis(self) -> Optional[Dict[str, Any]]:
        """Generate trend analysis from historical benchmarks."""
        if len(self.benchmark_history) < 2:
            return None
        
        # Extract trend data
        timestamps = [b["timestamp"] for b in self.benchmark_history]
        avg_scores = [b["performance_statistics"]["avg_score"] for b in self.benchmark_history]
        avg_durations = [b["performance_statistics"]["avg_duration"] for b in self.benchmark_history]
        success_rates = [b["performance_statistics"]["avg_success_rate"] for b in self.benchmark_history]
        
        # Calculate trends
        recent_benchmarks = self.benchmark_history[-3:]  # Last 3 benchmarks
        
        score_trend = "IMPROVING" if len(recent_benchmarks) >= 2 and recent_benchmarks[-1]["performance_statistics"]["avg_score"] > recent_benchmarks[0]["performance_statistics"]["avg_score"] else "STABLE" if len(recent_benchmarks) >= 2 and abs(recent_benchmarks[-1]["performance_statistics"]["avg_score"] - recent_benchmarks[0]["performance_statistics"]["avg_score"]) < 5 else "DECLINING"
        
        return {
            "total_benchmarks": len(self.benchmark_history),
            "time_span_days": (timestamps[-1] - timestamps[0]) / 86400,
            "score_trend": score_trend,
            "current_avg_score": avg_scores[-1],
            "best_score": max(avg_scores),
            "performance_improvement": avg_scores[-1] - avg_scores[0] if len(avg_scores) >= 2 else 0,
            "stability_rating": "HIGH" if statistics.stdev(avg_scores[-5:]) < 5 else "MEDIUM" if statistics.stdev(avg_scores[-5:]) < 15 else "LOW"
        }


async def main():
    """Run cascade benchmarking suite."""
    benchmark = CascadeBenchmark()
    
    print("🎯 CASCADE SYSTEM BENCHMARKING")
    print("=" * 50)
    
    # Run benchmark suite
    analysis = await benchmark.run_benchmark_suite(iterations=3)
    
    # Generate trend analysis if available
    trend = benchmark.generate_trend_analysis()
    if trend:
        print(f"\n📈 TREND ANALYSIS:")
        print(f"   Total Benchmarks: {trend['total_benchmarks']}")
        print(f"   Score Trend: {trend['score_trend']}")
        print(f"   Performance Improvement: {trend['performance_improvement']:+.1f} points")
        print(f"   Stability Rating: {trend['stability_rating']}")
    
    print(f"\n✅ Benchmarking complete! Results saved to: {benchmark.benchmark_file}")


if __name__ == "__main__":
    asyncio.run(main())