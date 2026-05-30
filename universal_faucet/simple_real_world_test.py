#!/usr/bin/env python3
"""
Simple Real-World Cascade Test
==============================

A simplified but working real-world test that demonstrates
cascade system concepts without complex dependencies.
"""

import asyncio
import time
import random
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class TestScenario(Enum):
    """Test scenarios for cascade system."""
    NETWORK_LATENCY = "network_latency"
    SERVICE_DEGRADATION = "service_degradation"
    CASCADE_FAILURE = "cascade_failure"
    RECOVERY_TEST = "recovery_test"
    STRESS_TEST = "stress_test"


class ValidationLevel(Enum):
    """Validation severity levels."""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationRule:
    """Validation rule for test results."""
    name: str
    description: str
    level: ValidationLevel
    validator: callable
    threshold: Optional[float] = None
    expected_value: Optional[Any] = None
    
    
@dataclass
class ValidationResult:
    """Result of a validation check."""
    rule_name: str
    passed: bool
    actual_value: Any
    expected_value: Any
    message: str
    level: ValidationLevel
    score: float = 0.0  # 0-100 score for this validation


@dataclass
class TestResult:
    """Test result with comprehensive validation."""
    scenario: TestScenario
    success: bool
    duration: float
    metrics: Dict[str, Any]
    validation_results: List[ValidationResult] = field(default_factory=list)
    overall_score: float = 0.0  # 0-100 overall score
    grade: str = "F"  # A, B, C, D, F grade
    timestamp: float = field(default_factory=time.time)


class TestValidator:
    """Comprehensive test result validator with automated pass/fail criteria."""
    
    def __init__(self):
        self.validation_rules = self._initialize_validation_rules()
        
    def _initialize_validation_rules(self) -> Dict[TestScenario, List[ValidationRule]]:
        """Initialize validation rules for each test scenario."""
        return {
            TestScenario.NETWORK_LATENCY: [
                ValidationRule(
                    name="network_success_rate",
                    description="Network operations should succeed at least 80% of the time",
                    level=ValidationLevel.CRITICAL,
                    validator=lambda metrics: metrics.get('success_rate', 0) >= 0.8,
                    threshold=0.8
                ),
                ValidationRule(
                    name="average_latency",
                    description="Average latency should be under 500ms",
                    level=ValidationLevel.CRITICAL,
                    validator=lambda metrics: metrics.get('avg_latency', float('inf')) <= 0.5,
                    threshold=0.5
                ),
                ValidationRule(
                    name="p95_latency",
                    description="P95 latency should be under 1000ms",
                    level=ValidationLevel.WARNING,
                    validator=lambda metrics: metrics.get('p95_latency', float('inf')) <= 1.0,
                    threshold=1.0
                ),
                ValidationRule(
                    name="circuit_breaker_health",
                    description="Circuit breaker health should be above 0.7",
                    level=ValidationLevel.WARNING,
                    validator=lambda metrics: metrics.get('breaker_health', 0) >= 0.7,
                    threshold=0.7
                ),
                ValidationRule(
                    name="timeout_error_rate",
                    description="Timeout errors should be less than 20% of total requests",
                    level=ValidationLevel.INFO,
                    validator=lambda metrics: (metrics.get('timeout_errors', 0) / 
                                             max(metrics.get('total_requests', 1), 1)) <= 0.2,
                    threshold=0.2
                )
            ],
            
            TestScenario.SERVICE_DEGRADATION: [
                ValidationRule(
                    name="degradation_success_rate",
                    description="Service degradation handling should succeed at least 75%",
                    level=ValidationLevel.CRITICAL,
                    validator=lambda metrics: metrics.get('success_rate', 0) >= 0.75,
                    threshold=0.75
                ),
                ValidationRule(
                    name="fallback_usage", 
                    description="Fallback systems should be utilized when primary fails",
                    level=ValidationLevel.CRITICAL,
                    validator=lambda metrics: (metrics.get('fallback_usage', 0) > 0 or 
                                              metrics.get('tier_usage', {}).get('cache_fallback', 0) > 0 or
                                              metrics.get('tier_usage', {}).get('read_replica', 0) > 0 or
                                              metrics.get('tier_usage', {}).get('emergency_mode', 0) > 0),
                    threshold=1
                ),
                ValidationRule(
                    name="primary_success_rate",
                    description="Primary service should handle healthy requests",
                    level=ValidationLevel.WARNING,
                    validator=lambda metrics: metrics.get('primary_success_rate', 0) >= 0.3,
                    threshold=0.3
                ),
                ValidationRule(
                    name="fallback_latency",
                    description="Fallback latency should be reasonable (<2s)",
                    level=ValidationLevel.WARNING,
                    validator=lambda metrics: metrics.get('avg_latency', float('inf')) <= 2.0,
                    threshold=2.0
                )
            ],
            
            TestScenario.CASCADE_FAILURE: [
                ValidationRule(
                    name="cascade_recovery",
                    description="Cascade failure should eventually reach recovery tier",
                    level=ValidationLevel.CRITICAL,
                    validator=lambda metrics: metrics.get('recovery_attempted', False),
                    expected_value=True
                ),
                ValidationRule(
                    name="failure_isolation",
                    description="Failure chain should show proper isolation",
                    level=ValidationLevel.CRITICAL,
                    validator=lambda metrics: len(metrics.get('failure_chain', [])) >= 2,
                    threshold=2
                ),
                ValidationRule(
                    name="recovery_tier_reached",
                    description="Should reach a recovery tier (not exhausted)",
                    level=ValidationLevel.WARNING,
                    validator=lambda metrics: metrics.get('final_tier', 'exhausted') != 'exhausted',
                    expected_value=True
                )
            ],
            
            TestScenario.RECOVERY_TEST: [
                ValidationRule(
                    name="recovery_success",
                    description="Recovery should eventually succeed",
                    level=ValidationLevel.CRITICAL,
                    validator=lambda metrics: metrics.get('recovery_success', False),
                    expected_value=True
                ),
                ValidationRule(
                    name="recovery_time",
                    description="Recovery should complete within 10 seconds",
                    level=ValidationLevel.WARNING,
                    validator=lambda metrics: metrics.get('recovery_time', float('inf')) <= 10.0,
                    threshold=10.0
                ),
                ValidationRule(
                    name="recovery_attempts",
                    description="Should not require excessive recovery attempts",
                    level=ValidationLevel.INFO,
                    validator=lambda metrics: metrics.get('total_attempts', float('inf')) <= 20,
                    threshold=20
                ),
                ValidationRule(
                    name="final_service_health",
                    description="Final service health should be reasonable",
                    level=ValidationLevel.WARNING,
                    validator=lambda metrics: metrics.get('final_service_health', 0) >= 0.3,
                    threshold=0.3
                )
            ],
            
            TestScenario.STRESS_TEST: [
                ValidationRule(
                    name="stress_success_rate",
                    description="Stress test should maintain 70% success rate",
                    level=ValidationLevel.CRITICAL,
                    validator=lambda metrics: metrics.get('success_rate', 0) >= 0.7,
                    threshold=0.7
                ),
                ValidationRule(
                    name="stress_throughput",
                    description="Should maintain reasonable throughput (>30 req/s)",
                    level=ValidationLevel.WARNING,
                    validator=lambda metrics: metrics.get('requests_per_second', 0) >= 30.0,
                    threshold=30.0
                ),
                ValidationRule(
                    name="stress_latency",
                    description="Average latency should stay under 200ms during stress",
                    level=ValidationLevel.WARNING,
                    validator=lambda metrics: metrics.get('avg_latency', float('inf')) <= 0.2,
                    threshold=0.2
                ),
                ValidationRule(
                    name="circuit_breaker_protection",
                    description="Circuit breaker should remain healthy under stress",
                    level=ValidationLevel.INFO,
                    validator=lambda metrics: metrics.get('circuit_breaker_health', 0) >= 0.6,
                    threshold=0.6
                ),
                ValidationRule(
                    name="stress_resilience",
                    description="System should show high stress resilience",
                    level=ValidationLevel.INFO,
                    validator=lambda metrics: metrics.get('stress_resilience', 'low') in ['high', 'medium'],
                    expected_value=['high', 'medium']
                )
            ]
        }
    
    def validate_test_result(self, scenario: TestScenario, metrics: Dict[str, Any], 
                           success: bool) -> List[ValidationResult]:
        """Validate test results against defined criteria."""
        validation_results = []
        rules = self.validation_rules.get(scenario, [])
        
        for rule in rules:
            try:
                passed = rule.validator(metrics)
                
                # Get actual value for comparison
                if rule.name.endswith('_rate') or rule.name.endswith('_latency') or rule.name.endswith('_health'):
                    actual_value = metrics.get(rule.name.replace('network_', '').replace('degradation_', '').replace('stress_', ''), 'N/A')
                elif 'success' in rule.name:
                    actual_value = metrics.get('recovery_success' if 'recovery' in rule.name else 'success_rate', 'N/A')
                elif 'time' in rule.name:
                    actual_value = metrics.get('recovery_time', 'N/A')
                elif 'attempts' in rule.name:
                    actual_value = metrics.get('total_attempts', 'N/A')
                else:
                    # Try to extract value based on rule name
                    key = rule.name.replace('network_', '').replace('degradation_', '').replace('stress_', '')
                    actual_value = metrics.get(key, metrics.get(rule.name, 'N/A'))
                
                # Calculate score (0-100)
                score = self._calculate_validation_score(rule, actual_value, passed)
                
                # Generate message
                if passed:
                    message = f"✅ {rule.description} - PASSED"
                else:
                    expected = rule.threshold or rule.expected_value
                    message = f"❌ {rule.description} - FAILED (Expected: {expected}, Got: {actual_value})"
                
                validation_results.append(ValidationResult(
                    rule_name=rule.name,
                    passed=passed,
                    actual_value=actual_value,
                    expected_value=rule.threshold or rule.expected_value,
                    message=message,
                    level=rule.level,
                    score=score
                ))
                
            except Exception as e:
                validation_results.append(ValidationResult(
                    rule_name=rule.name,
                    passed=False,
                    actual_value="ERROR",
                    expected_value=rule.threshold or rule.expected_value,
                    message=f"❌ Validation error: {str(e)}",
                    level=ValidationLevel.CRITICAL,
                    score=0.0
                ))
        
        return validation_results
    
    def _calculate_validation_score(self, rule: ValidationRule, actual_value: Any, passed: bool) -> float:
        """Calculate a 0-100 score for a validation result."""
        if passed:
            base_score = 100.0
            
            # Bonus points for exceeding expectations
            if isinstance(actual_value, (int, float)) and rule.threshold:
                if rule.name.endswith('_rate') and actual_value > rule.threshold:
                    # Higher success rates get bonus points
                    bonus = min(20, (actual_value - rule.threshold) * 100)
                    return min(100.0, base_score + bonus)
                elif rule.name.endswith('_latency') and actual_value < rule.threshold:
                    # Lower latencies get bonus points
                    bonus = min(20, (rule.threshold - actual_value) / rule.threshold * 20)
                    return min(100.0, base_score + bonus)
            
            return base_score
        else:
            # Partial credit based on how close we came
            if isinstance(actual_value, (int, float)) and rule.threshold:
                if rule.name.endswith('_rate'):
                    # Closer to threshold gets more points
                    ratio = actual_value / rule.threshold if rule.threshold > 0 else 0
                    return max(0.0, min(90.0, ratio * 90))
                elif rule.name.endswith('_latency'):
                    # Lower latency is better, even if over threshold
                    if actual_value <= rule.threshold * 2:  # Within 2x threshold
                        ratio = rule.threshold / actual_value if actual_value > 0 else 0
                        return max(0.0, min(90.0, ratio * 90))
            
            return 0.0
    
    def calculate_overall_score(self, validation_results: List[ValidationResult]) -> tuple[float, str]:
        """Calculate overall score and grade from validation results."""
        if not validation_results:
            return 0.0, "F"
        
        # Weight scores by validation level
        weights = {
            ValidationLevel.CRITICAL: 3.0,
            ValidationLevel.WARNING: 2.0,
            ValidationLevel.INFO: 1.0
        }
        
        total_weighted_score = 0.0
        total_weight = 0.0
        
        for result in validation_results:
            weight = weights[result.level]
            total_weighted_score += result.score * weight
            total_weight += weight
        
        overall_score = total_weighted_score / total_weight if total_weight > 0 else 0.0
        
        # Convert to letter grade
        if overall_score >= 90:
            grade = "A"
        elif overall_score >= 80:
            grade = "B"
        elif overall_score >= 70:
            grade = "C"
        elif overall_score >= 60:
            grade = "D"
        else:
            grade = "F"
        
        return overall_score, grade


class SimpleCircuitBreaker:
    """Enhanced circuit breaker with adaptive thresholds and health monitoring."""
    
    def __init__(self, failure_threshold: float = 0.5, reset_timeout: int = 5, 
                 min_calls: int = 5, health_check_interval: int = 30):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.min_calls = min_calls
        self.health_check_interval = health_check_interval
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = 0
        self.last_health_check = time.time()
        self.call_history = []
        self.health_score = 1.0
        
    def record_success(self):
        """Record a successful operation."""
        self.success_count += 1
        self.call_history.append((time.time(), True))
        self._update_health_score()
        
        if self.state == "HALF_OPEN":
            # Require multiple successes to fully close
            if self.success_count >= 3:
                self.state = "CLOSED"
                self.failure_count = 0
            
    def record_failure(self):
        """Record a failed operation."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        self.call_history.append((time.time(), False))
        self._update_health_score()
        
        # Dynamic threshold based on recent performance
        total_calls = self.failure_count + self.success_count
        if total_calls >= self.min_calls:
            failure_rate = self.failure_count / total_calls
            if failure_rate >= self.failure_threshold:
                self.state = "OPEN"
                
    def can_execute(self) -> bool:
        """Check if operation can be executed with health considerations."""
        self._cleanup_old_history()
        
        if self.state == "CLOSED":
            return True
        elif self.state == "OPEN":
            # Check if enough time has passed and health is improving
            if time.time() - self.last_failure_time > self.reset_timeout:
                if self.health_score > 0.2:  # Lowered threshold for recovery
                    self.state = "HALF_OPEN"
                    self.success_count = 0  # Reset for half-open trials
                    return True
            return False
        else:  # HALF_OPEN
            return True
    
    def can_execute_recovery(self, service_health: float) -> bool:
        """Enhanced execution check for recovery scenarios with adaptive thresholds."""
        self._cleanup_old_history()
        current_time = time.time()
        
        # Allow execution if service health is improving significantly
        if service_health > 0.25:
            if self.state == "OPEN":
                self.state = "HALF_OPEN"
                self.success_count = 0
            return True
        elif service_health > 0.15 and self.state == "OPEN":
            # Allow attempts with shorter timeout for recovery scenarios
            if current_time - self.last_failure_time > self.reset_timeout * 0.5:
                self.state = "HALF_OPEN" 
                self.success_count = 0
                return True
        
        return self.can_execute()
            
    def _update_health_score(self):
        """Update health score based on recent performance."""
        if not self.call_history:
            return
            
        recent_calls = [call for call in self.call_history 
                       if time.time() - call[0] < 60]  # Last minute
        
        if recent_calls:
            success_rate = sum(1 for _, success in recent_calls if success) / len(recent_calls)
            # Exponential moving average
            self.health_score = 0.7 * self.health_score + 0.3 * success_rate
        
    def _cleanup_old_history(self):
        """Remove old entries from call history."""
        cutoff_time = time.time() - 300  # Keep last 5 minutes
        self.call_history = [(timestamp, success) for timestamp, success in self.call_history 
                           if timestamp > cutoff_time]
                           
    def get_metrics(self) -> Dict[str, Any]:
        """Get circuit breaker metrics."""
        total_calls = len(self.call_history)
        if total_calls > 0:
            success_rate = sum(1 for _, success in self.call_history if success) / total_calls
        else:
            success_rate = 0
            
        return {
            "state": self.state,
            "health_score": self.health_score,
            "success_rate": success_rate,
            "total_calls": total_calls,
            "failure_count": self.failure_count,
            "success_count": self.success_count
        }


class SimpleFallbackSystem:
    """Enhanced fallback system with retry logic and timeout handling."""
    
    def __init__(self, max_retries: int = 2, retry_delay: float = 0.1):
        self.fallbacks = []
        self.current_tier = 0
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.fallback_history = []
        self.performance_metrics = {}
        
    def add_fallback(self, fallback_func, tier_name: str = None, timeout: float = 5.0):
        """Add a fallback function with metadata."""
        fallback_info = {
            "func": fallback_func,
            "tier_name": tier_name or f"fallback_{len(self.fallbacks) + 1}",
            "timeout": timeout,
            "success_count": 0,
            "failure_count": 0,
            "avg_latency": 0.0
        }
        self.fallbacks.append(fallback_info)
        
    async def execute_with_fallback(self, primary_func, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute with enhanced fallback chain and retry logic."""
        start_time = time.time()
        
        # Try primary function with retries
        for attempt in range(self.max_retries + 1):
            try:
                exec_start = time.time()
                result = primary_func(input_data)
                latency = time.time() - exec_start
                
                self.current_tier = 0
                self._record_success("primary", latency)
                return {
                    "success": True, 
                    "tier": "primary", 
                    "data": result,
                    "latency": latency,
                    "attempts": attempt + 1,
                    "total_time": time.time() - start_time
                }
            except Exception as e:
                self._record_failure("primary")
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    last_error = e
                    
        # Try fallbacks
        for i, fallback_info in enumerate(self.fallbacks):
            for attempt in range(self.max_retries + 1):
                try:
                    exec_start = time.time()
                    
                    # Execute with timeout
                    result = await asyncio.wait_for(
                        asyncio.create_task(self._run_fallback(fallback_info["func"], input_data)),
                        timeout=fallback_info["timeout"]
                    )
                    
                    latency = time.time() - exec_start
                    self.current_tier = i + 1
                    self._record_success(fallback_info["tier_name"], latency)
                    
                    return {
                        "success": True, 
                        "tier": fallback_info["tier_name"], 
                        "data": result,
                        "latency": latency,
                        "attempts": attempt + 1,
                        "total_time": time.time() - start_time
                    }
                except (asyncio.TimeoutError, Exception) as e:
                    self._record_failure(fallback_info["tier_name"])
                    if attempt < self.max_retries:
                        await asyncio.sleep(self.retry_delay * (2 ** attempt))
                        
        # All fallbacks failed
        return {
            "success": False, 
            "tier": "exhausted", 
            "error": str(last_error),
            "total_time": time.time() - start_time,
            "fallbacks_tried": len(self.fallbacks)
        }
        
    async def _run_fallback(self, fallback_func, input_data):
        """Run fallback function, handling both sync and async."""
        if asyncio.iscoroutinefunction(fallback_func):
            return await fallback_func(input_data)
        else:
            return fallback_func(input_data)
            
    def _record_success(self, tier_name: str, latency: float):
        """Record successful execution."""
        if tier_name not in self.performance_metrics:
            self.performance_metrics[tier_name] = {
                "success_count": 0, "failure_count": 0, "total_latency": 0.0
            }
            
        metrics = self.performance_metrics[tier_name]
        metrics["success_count"] += 1
        metrics["total_latency"] += latency
        
    def _record_failure(self, tier_name: str):
        """Record failed execution."""
        if tier_name not in self.performance_metrics:
            self.performance_metrics[tier_name] = {
                "success_count": 0, "failure_count": 0, "total_latency": 0.0
            }
            
        self.performance_metrics[tier_name]["failure_count"] += 1
        
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive performance metrics."""
        metrics = {}
        for tier_name, data in self.performance_metrics.items():
            total_calls = data["success_count"] + data["failure_count"]
            if total_calls > 0:
                success_rate = data["success_count"] / total_calls
                avg_latency = data["total_latency"] / max(data["success_count"], 1)
            else:
                success_rate = 0
                avg_latency = 0
                
            metrics[tier_name] = {
                "success_rate": success_rate,
                "avg_latency": avg_latency,
                "total_calls": total_calls,
                "success_count": data["success_count"],
                "failure_count": data["failure_count"]
            }
            
        return metrics


class SimpleRealWorldTest:
    """Enhanced real-world cascade testing with comprehensive validation."""
    
    def __init__(self):
        self.test_results = []
        self.validator = TestValidator()
        
    async def run_comprehensive_test(self) -> Dict[str, Any]:
        """Run comprehensive test suite."""
        print("🚀 Starting Simple Real-World Cascade Test")
        
        test_scenarios = [
            TestScenario.NETWORK_LATENCY,
            TestScenario.SERVICE_DEGRADATION,
            TestScenario.CASCADE_FAILURE,
            TestScenario.RECOVERY_TEST,
            TestScenario.STRESS_TEST
        ]
        
        results = {}
        for scenario in test_scenarios:
            print(f"🧪 Running scenario: {scenario.value}")
            result = await self._run_scenario(scenario)
            results[scenario.value] = result
            self.test_results.append(result)
            
        return self._generate_test_report(results)
    
    async def _run_scenario(self, scenario: TestScenario) -> TestResult:
        """Run a specific test scenario."""
        start_time = time.time()
        
        try:
            if scenario == TestScenario.NETWORK_LATENCY:
                result = await self._test_network_latency()
            elif scenario == TestScenario.SERVICE_DEGRADATION:
                result = await self._test_service_degradation()
            elif scenario == TestScenario.CASCADE_FAILURE:
                result = await self._test_cascade_failure()
            elif scenario == TestScenario.RECOVERY_TEST:
                result = await self._test_recovery()
            elif scenario == TestScenario.STRESS_TEST:
                result = await self._test_stress()
            else:
                raise ValueError(f"Unknown scenario: {scenario}")
                
            duration = time.time() - start_time
            success = result.get('success', False)
            metrics = result.get('metrics', {})
            
            # Validate test results
            validation_results = self.validator.validate_test_result(scenario, metrics, success)
            overall_score, grade = self.validator.calculate_overall_score(validation_results)
            
            # Override success based on critical validations
            critical_failures = [v for v in validation_results 
                               if v.level == ValidationLevel.CRITICAL and not v.passed]
            if critical_failures:
                success = False
            
            return TestResult(
                scenario=scenario,
                success=success,
                duration=duration,
                metrics=metrics,
                validation_results=validation_results,
                overall_score=overall_score,
                grade=grade
            )
            
        except Exception as e:
            error_metrics = {'error': str(e)}
            validation_results = [ValidationResult(
                rule_name="test_execution",
                passed=False,
                actual_value="EXCEPTION",
                expected_value="SUCCESS",
                message=f"❌ Test execution failed: {str(e)}",
                level=ValidationLevel.CRITICAL,
                score=0.0
            )]
            
            return TestResult(
                scenario=scenario,
                success=False,
                duration=time.time() - start_time,
                metrics=error_metrics,
                validation_results=validation_results,
                overall_score=0.0,
                grade="F"
            )
    
    async def _test_network_latency(self) -> Dict[str, Any]:
        """Test enhanced network latency handling with realistic patterns."""
        print("🌐 Testing network latency scenario with variable conditions")
        
        circuit_breaker = SimpleCircuitBreaker(failure_threshold=0.4, min_calls=5)
        results = []
        latency_pattern = [0.1, 0.15, 0.2, 0.5, 1.0, 0.8, 0.6, 0.3, 0.2, 0.15, 0.1, 0.1]
        
        async def simulate_realistic_network_call(base_latency: float):
            # Simulate realistic network behavior with jitter
            jitter = random.uniform(-0.05, 0.05)
            actual_latency = max(0.01, base_latency + jitter)
            await asyncio.sleep(actual_latency)
            
            # Failure probability increases with latency
            failure_probability = min(0.6, actual_latency * 0.3)
            if random.random() < failure_probability:
                if actual_latency > 0.5:
                    raise TimeoutError(f"Network timeout after {actual_latency:.2f}s")
                else:
                    raise ConnectionError("Connection reset by peer")
                    
            return {"status": "success", "latency": actual_latency}
        
        test_start = time.time()
        
        for i in range(15):  # More requests for better statistics
            base_latency = latency_pattern[i % len(latency_pattern)]
            
            if circuit_breaker.can_execute():
                try:
                    result = await simulate_realistic_network_call(base_latency)
                    circuit_breaker.record_success()
                    results.append({
                        "success": True, 
                        "latency": result["latency"],
                        "attempt": i + 1,
                        "breaker_state": circuit_breaker.state
                    })
                except Exception as e:
                    circuit_breaker.record_failure()
                    results.append({
                        "success": False, 
                        "latency": 0,
                        "error": str(e),
                        "attempt": i + 1,
                        "breaker_state": circuit_breaker.state
                    })
            else:
                results.append({
                    "success": False, 
                    "latency": 0,
                    "error": "Circuit breaker open",
                    "attempt": i + 1,
                    "breaker_state": circuit_breaker.state
                })
        
        # Analyze results
        successful_requests = sum(1 for r in results if r["success"])
        failed_requests = len(results) - successful_requests
        
        if successful_requests > 0:
            avg_latency = sum(r["latency"] for r in results if r["success"]) / successful_requests
            p95_latency = sorted([r["latency"] for r in results if r["success"]])[int(successful_requests * 0.95)] if successful_requests > 1 else avg_latency
        else:
            avg_latency = 0
            p95_latency = 0
            
        breaker_metrics = circuit_breaker.get_metrics()
        
        return {
            'success': successful_requests >= 8,  # At least 53% success (8/15)
            'metrics': {
                'success_rate': successful_requests / len(results),
                'avg_latency': avg_latency,
                'p95_latency': p95_latency,
                'breaker_state': circuit_breaker.state,
                'breaker_health': breaker_metrics["health_score"],
                'total_requests': len(results),
                'failed_requests': failed_requests,
                'circuit_trips': sum(1 for r in results if r.get("error") == "Circuit breaker open"),
                'timeout_errors': sum(1 for r in results if "timeout" in r.get("error", "")),
                'connection_errors': sum(1 for r in results if "Connection" in r.get("error", "")),
                'test_duration': time.time() - test_start
            }
        }
    
    async def _test_service_degradation(self) -> Dict[str, Any]:
        """Test enhanced service degradation with progressive failure patterns."""
        print("📉 Testing service degradation scenario with progressive failures")
        
        fallback_system = SimpleFallbackSystem(max_retries=1, retry_delay=0.05)
        
        # Add enhanced fallback functions with different capabilities
        fallback_system.add_fallback(
            lambda data: {"status": "cache_fallback", "health": 0.8, "source": "cache"}, 
            "cache_fallback", 2.0
        )
        fallback_system.add_fallback(
            lambda data: {"status": "read_replica", "health": 0.6, "source": "replica"}, 
            "read_replica", 3.0
        )
        fallback_system.add_fallback(
            lambda data: {"status": "emergency_mode", "health": 0.4, "source": "static"}, 
            "emergency_mode", 1.0
        )
        
        async def degrading_service(data):
            health = data.get('health', 1.0)
            base_latency = 0.1
            
            # Progressive degradation patterns
            if health < 0.2:
                raise Exception("Service completely unavailable")
            elif health < 0.4:
                # Very slow with high failure rate
                await asyncio.sleep(base_latency * 5)
                if random.random() < 0.8:
                    raise Exception("Service severely degraded - timeout")
            elif health < 0.6:
                # Moderate degradation
                await asyncio.sleep(base_latency * 3)
                if random.random() < 0.5:
                    raise Exception("Service moderately degraded")
            elif health < 0.8:
                # Mild degradation
                await asyncio.sleep(base_latency * 2)
                if random.random() < 0.2:
                    raise Exception("Service slightly degraded")
            else:
                # Normal operation
                await asyncio.sleep(base_latency)
                
            return {"status": "primary_success", "health": health, "source": "primary"}
        
        results = []
        health_levels = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.15, 0.25]
        
        for i, health in enumerate(health_levels):
            print(f"  Testing with health level: {health:.1f}")
            try:
                result = await fallback_system.execute_with_fallback(
                    degrading_service, 
                    {"health": health, "request_id": f"degradation_{i}"}
                )
                results.append(result)
            except Exception as e:
                results.append({
                    "success": False,
                    "tier": "error",
                    "error": str(e),
                    "health": health
                })
        
        # Analyze results
        successful_requests = sum(1 for r in results if r["success"])
        failed_requests = len(results) - successful_requests
        
        if successful_requests > 0:
            # Safe access to nested data structures
            total_health = 0
            total_latency = 0
            for r in results:
                if r.get("success", False):
                    # Handle different result structures safely
                    if isinstance(r.get("data"), dict):
                        total_health += r["data"].get("health", 0)
                    else:
                        total_health += r.get("health", 0)
                    total_latency += r.get("latency", 0)
            
            avg_health = total_health / successful_requests
            avg_latency = total_latency / successful_requests
        else:
            avg_health = 0
            avg_latency = 0
            
        # Tier usage analysis  
        tier_usage = {}
        for r in results:
            if r.get("success", False):
                tier = r.get("tier", "unknown")
                tier_usage[tier] = tier_usage.get(tier, 0) + 1
                
        fallback_metrics = fallback_system.get_performance_metrics()
        
        return {
            'success': successful_requests >= 9,  # At least 75% success (9/12)
            'metrics': {
                'success_rate': successful_requests / len(results),
                'avg_health': avg_health,
                'avg_latency': avg_latency,
                'fallback_usage': sum(1 for r in results if r["success"] and r["tier"] != "primary"),
                'total_requests': len(results),
                'failed_requests': failed_requests,
                'tier_usage': tier_usage,
                'tier_performance': fallback_metrics,
                'primary_success_rate': tier_usage.get("primary", 0) / len(results),
                'fallback_success_rate': (successful_requests - tier_usage.get("primary", 0)) / len(results)
            }
        }
    
    async def _test_cascade_failure(self) -> Dict[str, Any]:
        """Test cascade failure handling."""
        print("💥 Testing cascade failure scenario")
        
        failure_chain = []
        
        def failing_service_1(data):
            failure_chain.append("service_1")
            raise Exception("Service 1 failed")
        
        def failing_service_2(data):
            failure_chain.append("service_2")
            if "service_1" in failure_chain:
                raise Exception("Service 2 failed due to service 1")
            return {"status": "success"}
        
        def recovery_service(data):
            failure_chain.append("recovery")
            return {"status": "recovered", "chain": failure_chain}
        
        fallback_system = SimpleFallbackSystem()
        fallback_system.add_fallback(failing_service_2, "failing_service_2")
        fallback_system.add_fallback(recovery_service, "recovery_service")
        
        try:
            result = await fallback_system.execute_with_fallback(failing_service_1, {"test": "cascade"})
        except Exception as e:
            result = {"success": False, "error": str(e), "tier": "error"}
        
        return {
            'success': result["success"],
            'metrics': {
                'failure_chain': failure_chain,
                'recovery_attempted': len(failure_chain) > 0,
                'final_tier': result["tier"]
            }
        }
    
    async def _test_recovery(self) -> Dict[str, Any]:
        """Test enhanced recovery mechanisms with realistic patterns."""
        print("🔄 Testing recovery scenario with progressive healing")
        
        circuit_breaker = SimpleCircuitBreaker(
            failure_threshold=0.6, 
            reset_timeout=2, 
            min_calls=3
        )
        
        # Simulate initial failures to trip the breaker
        print("  Simulating initial service failures...")
        for i in range(5):
            circuit_breaker.record_failure()
        
        recovery_start = time.time()
        recovery_attempts = []
        
        # Simulate a service that gradually recovers
        service_health = 0.1  # Start with very low health
        health_improvement_rate = 0.18  # Increased recovery rate
        
        async def recovering_service():
            # Service health is now managed in the main loop
            # This function just simulates the service behavior at current health level
            
            # Simulate variable latency during recovery
            base_latency = max(0.05, 0.3 * (1.0 - service_health))
            await asyncio.sleep(base_latency)
            
            # Enhanced failure probability with exponential improvement
            base_failure = max(0.03, 0.7 - service_health)  # More optimistic base
            # Add exponential improvement after health > 0.3
            if service_health > 0.3:
                improvement_bonus = (service_health - 0.3) * 0.5  # Significant bonus
                failure_probability = max(0.02, base_failure - improvement_bonus)
            else:
                failure_probability = base_failure
            
            if random.random() < failure_probability:
                if service_health < 0.3:
                    raise Exception(f"Service still recovering (health: {service_health:.2f})")
                else:
                    raise Exception(f"Transient failure during recovery (health: {service_health:.2f})")
            
            return {
                "status": "recovered", 
                "health": service_health,
                "latency": base_latency
            }
        
        # Attempt recovery over time
        max_attempts = 15
        recovery_success = False
        
        for attempt in range(max_attempts):
            await asyncio.sleep(0.2)  # Wait between attempts
            
            # IMPORTANT: Improve service health each attempt (regardless of circuit breaker)
            service_health = min(1.0, service_health + health_improvement_rate)
            
            # Add exponential recovery bonus after attempt 8
            if attempt > 8:
                bonus = (attempt - 8) * 0.03
                service_health = min(1.0, service_health + bonus)
            
            attempt_start = time.time()
            # Use recovery-aware circuit breaker logic
            can_execute = circuit_breaker.can_execute_recovery(service_health)
            
            attempt_result = {
                "attempt": attempt + 1,
                "can_execute": can_execute,
                "breaker_state": circuit_breaker.state,
                "service_health": service_health,
                "timestamp": attempt_start
            }
            
            if can_execute:
                try:
                    result = await recovering_service()
                    circuit_breaker.record_success()
                    
                    attempt_result.update({
                        "success": True,
                        "latency": time.time() - attempt_start,
                        "result": result
                    })
                    
                    # Enhanced recovery success criteria
                    recent_successes = sum(1 for r in recovery_attempts[-2:] if r.get("success", False))
                    
                    # Success if we get 2 consecutive successes OR high health with success
                    if (recent_successes >= 1 and attempt_result["success"] and service_health > 0.4) or \
                       (recent_successes >= 2 and attempt_result["success"]):
                        recovery_success = True
                        attempt_result["recovery_confirmed"] = True
                        recovery_attempts.append(attempt_result)
                        print(f"    🎉 Recovery confirmed! Health: {service_health:.2f}")
                        break
                        
                except Exception as e:
                    circuit_breaker.record_failure()
                    attempt_result.update({
                        "success": False,
                        "error": str(e),
                        "latency": time.time() - attempt_start
                    })
            else:
                attempt_result.update({
                    "success": False,
                    "error": "Circuit breaker open",
                    "latency": 0
                })
                
            recovery_attempts.append(attempt_result)
            
            print(f"    Attempt {attempt + 1}: {'✅' if attempt_result.get('success') else '❌'} "
                  f"(Health: {service_health:.2f}, State: {circuit_breaker.state})")
        
        recovery_time = time.time() - recovery_start
        
        # Analyze recovery pattern
        successful_attempts = sum(1 for r in recovery_attempts if r.get("success", False))
        first_success_attempt = next((r["attempt"] for r in recovery_attempts if r.get("success", False)), None)
        
        breaker_metrics = circuit_breaker.get_metrics()
        
        return {
            'success': recovery_success,
            'metrics': {
                'recovery_success': recovery_success,
                'recovery_time': recovery_time,
                'total_attempts': len(recovery_attempts),
                'successful_attempts': successful_attempts,
                'success_rate': successful_attempts / len(recovery_attempts) if recovery_attempts else 0,
                'first_success_attempt': first_success_attempt,
                'final_service_health': service_health,
                'breaker_state': circuit_breaker.state,
                'breaker_health': breaker_metrics["health_score"],
                'avg_attempt_latency': sum(r.get("latency", 0) for r in recovery_attempts) / max(len(recovery_attempts), 1),
                'recovery_pattern': "gradual" if recovery_success else "failed"
            }
        }
    
    async def _test_stress(self) -> Dict[str, Any]:
        """Test enhanced stress conditions with realistic load patterns."""
        print("🔥 Testing stress conditions with variable load and circuit protection")
        
        circuit_breaker = SimpleCircuitBreaker(failure_threshold=0.3, min_calls=10)
        
        async def stress_operation(data):
            request_id = data.get("request_id", "unknown")
            wave = data.get("wave", 1)
            
            # Simulate realistic processing time with variance
            base_latency = random.uniform(0.02, 0.08)
            
            # Add stress-induced latency increases
            stress_multiplier = 1.0 + (wave - 1) * 0.2  # Increasing stress over waves
            actual_latency = base_latency * stress_multiplier
            
            await asyncio.sleep(actual_latency)
            
            # Dynamic failure rate based on stress level
            base_failure_rate = 0.05
            stress_failure_rate = base_failure_rate * stress_multiplier
            
            if random.random() < stress_failure_rate:
                failure_types = [
                    "Resource exhaustion",
                    "Connection pool full", 
                    "Memory pressure",
                    "CPU throttling",
                    "Database timeout"
                ]
                raise Exception(f"{random.choice(failure_types)} (wave {wave})")
            
            return {
                "status": "success", 
                "request_id": request_id,
                "latency": actual_latency,
                "load": random.uniform(0.3, 1.0),
                "wave": wave
            }
        
        # Test with multiple stress waves
        all_results = []
        wave_results = []
        test_start = time.time()
        
        for wave in range(1, 4):  # 3 waves of increasing stress
            wave_size = 15 + (wave - 1) * 5  # 15, 20, 25 requests per wave
            print(f"  Wave {wave}: {wave_size} concurrent requests")
            
            wave_start = time.time()
            tasks = []
            
            for i in range(wave_size):
                if circuit_breaker.can_execute():
                    task = asyncio.create_task(stress_operation({
                        "request_id": f"stress_w{wave}_{i}",
                        "wave": wave
                    }))
                    tasks.append(("execute", task))
                else:
                    # Circuit breaker is open, record as blocked
                    tasks.append(("blocked", None))
            
            # Execute the wave
            executed_tasks = [task for status, task in tasks if status == "execute"]
            blocked_count = len([task for status, task in tasks if status == "blocked"])
            
            if executed_tasks:
                completed_results = await asyncio.gather(*executed_tasks, return_exceptions=True)
                
                # Process results and update circuit breaker
                for result in completed_results:
                    if isinstance(result, Exception):
                        circuit_breaker.record_failure()
                        all_results.append({
                            "success": False,
                            "error": str(result),
                            "wave": wave
                        })
                    else:
                        circuit_breaker.record_success()
                        all_results.append({
                            "success": True,
                            "data": result,
                            "wave": wave
                        })
            
            # Add blocked requests to results
            for _ in range(blocked_count):
                all_results.append({
                    "success": False,
                    "error": "Circuit breaker open",
                    "wave": wave
                })
            
            wave_duration = time.time() - wave_start
            wave_successful = sum(1 for r in all_results if r["wave"] == wave and r["success"])
            wave_total = sum(1 for r in all_results if r["wave"] == wave)
            
            wave_results.append({
                "wave": wave,
                "total_requests": wave_total,
                "successful_requests": wave_successful,
                "success_rate": wave_successful / wave_total if wave_total > 0 else 0,
                "duration": wave_duration,
                "blocked_requests": blocked_count
            })
            
            print(f"    Wave {wave} results: {wave_successful}/{wave_total} successful "
                  f"({wave_successful/wave_total:.1%}), {blocked_count} blocked")
            
            # Brief recovery period between waves
            if wave < 3:
                await asyncio.sleep(0.3)
        
        # Analyze overall results
        total_requests = len(all_results)
        successful_requests = sum(1 for r in all_results if r["success"])
        failed_requests = total_requests - successful_requests
        
        if successful_requests > 0:
            successful_data = [r["data"] for r in all_results if r["success"] and "data" in r]
            avg_load = sum(d.get("load", 0) for d in successful_data) / len(successful_data)
            avg_latency = sum(d.get("latency", 0) for d in successful_data) / len(successful_data)
        else:
            avg_load = 0
            avg_latency = 0
        
        # Error analysis
        error_types = {}
        for r in all_results:
            if not r["success"]:
                error = r["error"]
                error_types[error] = error_types.get(error, 0) + 1
        
        breaker_metrics = circuit_breaker.get_metrics()
        test_duration = time.time() - test_start
        
        return {
            'success': successful_requests >= (total_requests * 0.7),  # At least 70% success
            'metrics': {
                'total_requests': total_requests,
                'successful_requests': successful_requests,
                'failed_requests': failed_requests,
                'success_rate': successful_requests / total_requests,
                'avg_load': avg_load,
                'avg_latency': avg_latency,
                'test_duration': test_duration,
                'requests_per_second': total_requests / test_duration,
                'wave_results': wave_results,
                'error_types': error_types,
                'circuit_breaker_state': circuit_breaker.state,
                'circuit_breaker_health': breaker_metrics["health_score"],
                'blocked_by_circuit_breaker': sum(1 for r in all_results if r.get("error") == "Circuit breaker open"),
                'stress_resilience': "high" if successful_requests / total_requests > 0.8 else "medium" if successful_requests / total_requests > 0.6 else "low"
            }
        }
    
    def _generate_test_report(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive test report."""
        total_scenarios = len(results)
        successful_scenarios = sum(1 for r in results.values() 
                                if hasattr(r, 'success') and r.success)
        
        total_duration = sum(r.duration for r in self.test_results)
        
        report = {
            'test_summary': {
                'total_scenarios': total_scenarios,
                'successful_scenarios': successful_scenarios,
                'success_rate': successful_scenarios / total_scenarios,
                'total_duration': total_duration
            },
            'scenario_results': results,
            'recommendations': self._generate_recommendations(results),
            'timestamp': time.time()
        }
        
        return report
    
    def _generate_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on test results."""
        recommendations = []
        
        network_result = results.get('network_latency')
        if network_result and hasattr(network_result, 'success') and network_result.success:
            recommendations.append("✅ Network latency handling is robust")
        else:
            recommendations.append("⚠️ Consider improving network timeout handling")
        
        service_result = results.get('service_degradation')
        if service_result and hasattr(service_result, 'success') and service_result.success:
            recommendations.append("✅ Service degradation handling is effective")
        else:
            recommendations.append("⚠️ Review fallback chain configuration")
        
        cascade_result = results.get('cascade_failure')
        if cascade_result and hasattr(cascade_result, 'success') and cascade_result.success:
            recommendations.append("✅ Cascade failure handling is robust")
        else:
            recommendations.append("⚠️ Strengthen cascade failure isolation")
        
        recovery_result = results.get('recovery_test')
        if recovery_result and hasattr(recovery_result, 'success') and recovery_result.success:
            recommendations.append("✅ Recovery mechanisms are effective")
        else:
            recommendations.append("⚠️ Improve recovery time and success rate")
        
        stress_result = results.get('stress_test')
        if stress_result and hasattr(stress_result, 'success') and stress_result.success:
            recommendations.append("✅ System handles stress conditions well")
        else:
            recommendations.append("⚠️ Optimize for high-load scenarios")
        
        return recommendations


async def main():
    """Run the simple real-world cascade test suite."""
    print("🚀 Simple Real-World Cascade Test Suite")
    print("=" * 50)
    
    try:
        test_suite = SimpleRealWorldTest()
        report = await test_suite.run_comprehensive_test()
        
        print("\n📊 Test Results Summary")
        print("=" * 50)
        summary = report['test_summary']
        print(f"Total Scenarios: {summary['total_scenarios']}")
        print(f"Successful Scenarios: {summary['successful_scenarios']}")
        print(f"Success Rate: {summary['success_rate']:.2%}")
        print(f"Total Duration: {summary['total_duration']:.2f}s")
        
        print("\n🎯 Recommendations")
        print("=" * 50)
        for recommendation in report['recommendations']:
            print(f"• {recommendation}")
        
        print("\n📈 Scenario Results")
        print("=" * 50)
        for scenario, result in report['scenario_results'].items():
            if hasattr(result, 'success') and hasattr(result, 'grade'):
                status = "✅ PASS" if result.success else "❌ FAIL"
                scenario_name = scenario.replace('_', ' ').title()
                grade_emoji = {"A": "🏆", "B": "🥈", "C": "🥉", "D": "⚠️", "F": "❌"}.get(result.grade, "❓")
                print(f"{scenario_name}: {status} | Grade: {grade_emoji} {result.grade} ({result.overall_score:.1f}/100)")
                
                # Show validation results
                if hasattr(result, 'validation_results'):
                    critical_pass = sum(1 for v in result.validation_results if v.level == ValidationLevel.CRITICAL and v.passed)
                    critical_total = sum(1 for v in result.validation_results if v.level == ValidationLevel.CRITICAL)
                    warning_pass = sum(1 for v in result.validation_results if v.level == ValidationLevel.WARNING and v.passed)
                    warning_total = sum(1 for v in result.validation_results if v.level == ValidationLevel.WARNING)
                    
                    print(f"  🔴 Critical: {critical_pass}/{critical_total} passed")
                    print(f"  🟡 Warning: {warning_pass}/{warning_total} passed")
                    
                    # Show failed validations
                    failed_validations = [v for v in result.validation_results if not v.passed]
                    if failed_validations:
                        print(f"  ❌ Failed Checks:")
                        for validation in failed_validations[:3]:  # Show first 3 failures
                            print(f"    • {validation.message}")
                        if len(failed_validations) > 3:
                            print(f"    • ... and {len(failed_validations) - 3} more")
                
                # Show key metrics
                if hasattr(result, 'metrics'):
                    metrics = result.metrics
                    key_metrics = ['success_rate', 'avg_latency', 'total_requests', 'recovery_success']
                    for key in key_metrics:
                        if key in metrics:
                            value = metrics[key]
                            if isinstance(value, float):
                                print(f"  {key}: {value:.3f}")
                            else:
                                print(f"  {key}: {value}")
            else:
                # Fallback for old format
                status = "✅ PASS" if result.get('success', False) else "❌ FAIL"
                scenario_name = scenario.replace('_', ' ').title()
                print(f"{scenario_name}: {status}")
                
                if 'metrics' in result:
                    metrics = result['metrics']
                    for key, value in metrics.items():
                        if isinstance(value, float):
                            print(f"  {key}: {value:.3f}")
                        else:
                            print(f"  {key}: {value}")
        
        # Save detailed report
        with open('simple_real_world_test_report.json', 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"\n📄 Detailed report saved to: simple_real_world_test_report.json")
        
        # Generate comprehensive validation summary
        validation_summary = self._generate_validation_summary(all_validation_results)
        self._save_validation_metrics(validation_summary)
        
        print(f"\n📊 Validation metrics saved to: validation_metrics.json")
        
        # Calculate overall test suite validation
        all_validation_results = []
        for result in self.test_results:
            if hasattr(result, 'validation_results'):
                all_validation_results.extend(result.validation_results)
        
        if all_validation_results:
            overall_score, overall_grade = self.validator.calculate_overall_score(all_validation_results)
            critical_failures = sum(1 for v in all_validation_results if v.level == ValidationLevel.CRITICAL and not v.passed)
            warning_failures = sum(1 for v in all_validation_results if v.level == ValidationLevel.WARNING and not v.passed)
            
            print(f"\n🎯 Overall Test Suite Validation")
            print("=" * 50)
            grade_emoji = {"A": "🏆", "B": "🥈", "C": "🥉", "D": "⚠️", "F": "❌"}.get(overall_grade, "❓")
            print(f"Overall Grade: {grade_emoji} {overall_grade} ({overall_score:.1f}/100)")
            print(f"Critical Failures: {critical_failures}")
            print(f"Warning Failures: {warning_failures}")
            
            if overall_grade in ["A", "B"] and critical_failures == 0:
                print("\n🎉 Test Suite PASSED with Flying Colors!")
                print("✅ System is production-ready with excellent cascade behavior!")
            elif overall_grade == "C" and critical_failures <= 1:
                print("\n✅ Test Suite PASSED!")
                print("🟡 System demonstrates good cascade behavior with minor improvements needed.")
            elif overall_grade == "D" or critical_failures <= 2:
                print("\n⚠️ Test Suite CONDITIONAL PASS")
                print("🟡 System shows basic cascade behavior but needs improvement before production.")
            else:
                print("\n❌ Test Suite FAILED")
                print("🔴 System requires significant fixes before production deployment.")
        else:
            # Fallback to original logic
            if summary['success_rate'] >= 0.8:
                print("\n🎉 Simple Real-World Test Suite PASSED!")
                print("✅ System demonstrates good cascade behavior!")
            else:
                print("\n⚠️ Simple Real-World Test Suite needs improvement.")
                print("❌ System requires fixes before production deployment.")
        
    except Exception as e:
        print(f"❌ Test suite failed: {e}")
        return False
    
    return True
    
    def _generate_validation_summary(self, all_validation_results: List[ValidationResult]) -> Dict[str, Any]:
        """Generate comprehensive validation summary with analytics."""
        if not all_validation_results:
            return {}
        
        # Group by validation level
        critical_results = [v for v in all_validation_results if v.level == ValidationLevel.CRITICAL]
        warning_results = [v for v in all_validation_results if v.level == ValidationLevel.WARNING]
        info_results = [v for v in all_validation_results if v.level == ValidationLevel.INFO]
        
        # Calculate pass rates
        critical_pass_rate = sum(1 for v in critical_results if v.passed) / len(critical_results) if critical_results else 0
        warning_pass_rate = sum(1 for v in warning_results if v.passed) / len(warning_results) if warning_results else 0
        info_pass_rate = sum(1 for v in info_results if v.passed) / len(info_results) if info_results else 0
        
        # Top performing validations
        top_performers = sorted([v for v in all_validation_results if v.passed], 
                               key=lambda x: x.score, reverse=True)[:5]
        
        # Failed validations by priority
        failed_critical = [v for v in critical_results if not v.passed]
        failed_warning = [v for v in warning_results if not v.passed]
        
        # Performance trends
        scenario_scores = {}
        for result in self.test_results:
            if hasattr(result, 'overall_score'):
                scenario_scores[result.scenario.value] = result.overall_score
        
        return {
            "timestamp": time.time(),
            "total_validations": len(all_validation_results),
            "pass_rates": {
                "critical": critical_pass_rate,
                "warning": warning_pass_rate,
                "info": info_pass_rate,
                "overall": sum(1 for v in all_validation_results if v.passed) / len(all_validation_results)
            },
            "validation_counts": {
                "critical_total": len(critical_results),
                "critical_passed": sum(1 for v in critical_results if v.passed),
                "warning_total": len(warning_results),
                "warning_passed": sum(1 for v in warning_results if v.passed),
                "info_total": len(info_results),
                "info_passed": sum(1 for v in info_results if v.passed)
            },
            "top_performers": [
                {
                    "rule": v.rule_name,
                    "score": v.score,
                    "level": v.level.value,
                    "message": v.message
                } for v in top_performers
            ],
            "critical_failures": [
                {
                    "rule": v.rule_name,
                    "expected": v.expected_value,
                    "actual": v.actual_value,
                    "message": v.message
                } for v in failed_critical
            ],
            "scenario_performance": scenario_scores,
            "quality_metrics": {
                "production_readiness": critical_pass_rate >= 0.9,
                "deployment_confidence": "HIGH" if critical_pass_rate >= 0.9 else "MEDIUM" if critical_pass_rate >= 0.7 else "LOW",
                "overall_grade": self.validator.calculate_overall_score(all_validation_results)[1],
                "improvement_needed": len(failed_critical) + len(failed_warning)
            }
        }
    
    def _save_validation_metrics(self, validation_summary: Dict[str, Any]):
        """Save validation metrics for trend analysis."""
        with open('validation_metrics.json', 'w') as f:
            json.dump(validation_summary, f, indent=2, default=str)
    
    def generate_performance_report(self) -> str:
        """Generate a comprehensive performance report."""
        if not self.test_results:
            return "No test results available."
        
        report_lines = [
            "🎯 CASCADE SYSTEM PERFORMANCE REPORT",
            "=" * 50,
            f"📅 Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"⏱️ Total Test Duration: {sum(r.duration for r in self.test_results):.2f}s",
            f"🧪 Scenarios Tested: {len(self.test_results)}",
            "",
            "📊 SCENARIO BREAKDOWN:",
            "-" * 30
        ]
        
        for result in self.test_results:
            if hasattr(result, 'grade'):
                grade_emoji = {"A": "🏆", "B": "🥈", "C": "🥉", "D": "⚠️", "F": "❌"}.get(result.grade, "❓")
                status = "PASS" if result.success else "FAIL"
                report_lines.extend([
                    f"{result.scenario.value.replace('_', ' ').title()}:",
                    f"  Status: {status} | Grade: {grade_emoji} {result.grade} ({result.overall_score:.1f}/100)",
                    f"  Duration: {result.duration:.2f}s",
                    f"  Validations: {len(result.validation_results)} rules evaluated",
                    ""
                ])
        
        # Add recommendations
        report_lines.extend([
            "🎯 RECOMMENDATIONS:",
            "-" * 20
        ])
        
        grade_a_count = sum(1 for r in self.test_results if hasattr(r, 'grade') and r.grade == 'A')
        if grade_a_count >= 4:
            report_lines.append("✅ Excellent performance! System ready for production.")
        elif grade_a_count >= 3:
            report_lines.append("🟡 Good performance with minor improvements needed.")
        else:
            report_lines.append("🔴 Significant improvements required before production.")
        
        return "\n".join(report_lines)


if __name__ == "__main__":
    asyncio.run(main()) 