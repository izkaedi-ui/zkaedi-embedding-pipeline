"""
Unit tests for the Error Healing Framework
=========================================

Tests for quantum-precision error management and recovery strategies.
"""

import asyncio
import time
from typing import Any, Dict
from unittest.mock import AsyncMock, Mock, patch

import numpy as np
import pytest

# Import the components to test
from error_healing_framework import (DEFAULT_RETRY_BACKOFF, EPSILON_TOLERANCE,
                                     MAX_RETRY_ATTEMPTS, MAX_RETRY_BACKOFF,
                                     CircuitBreaker, ErrorCategory,
                                     ErrorClassifier, ErrorContext,
                                     ErrorHealingEngine, ErrorSeverity,
                                     QuantumAudioError, RecoveryStrategy,
                                     RetryConfig, quantum_error_healing)


class TestErrorContext:
    """Test error context data structure."""
    
    def test_error_context_initialization(self):
        """Test error context initialization."""
        context = ErrorContext(
            error_type="TestError",
            error_message="Test error message",
            severity=ErrorSeverity.ERROR,
            category=ErrorCategory.VALIDATION_ERROR,
            operation_name="test_operation",
            component_name="test_component"
        )
        
        assert context.error_type == "TestError"
        assert context.error_message == "Test error message"
        assert context.severity == ErrorSeverity.ERROR
        assert context.category == ErrorCategory.VALIDATION_ERROR
        assert context.operation_name == "test_operation"
        assert context.component_name == "test_component"
        assert context.retry_count == 0
        assert context.max_retries == MAX_RETRY_ATTEMPTS
        assert context.recovery_strategy == RecoveryStrategy.RETRY
    
    def test_error_context_to_dict(self):
        """Test error context serialization."""
        context = ErrorContext(
            error_type="TestError",
            error_message="Test error message",
            severity=ErrorSeverity.ERROR,
            category=ErrorCategory.VALIDATION_ERROR,
            custom_data={"key": "value"}
        )
        
        data = context.to_dict()
        
        assert data['error_type'] == "TestError"
        assert data['error_message'] == "Test error message"
        assert data['severity'] == "error"
        assert data['category'] == "validation_error"
        assert data['custom_data']['key'] == "value"
        assert 'timestamp' in data
    
    def test_error_context_to_json(self):
        """Test error context JSON serialization."""
        context = ErrorContext(
            error_type="TestError",
            error_message="Test error message"
        )
        
        json_str = context.to_json()
        
        assert "TestError" in json_str
        assert "Test error message" in json_str
        assert "error" in json_str


class TestErrorClassifier:
    """Test intelligent error classifier."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.classifier = ErrorClassifier()
    
    def test_classify_known_error_type(self):
        """Test classification of known error types."""
        error = ValueError("Invalid input")
        context = self.classifier.classify(error)
        
        assert context.error_type == "ValueError"
        assert context.category == ErrorCategory.VALIDATION_ERROR
        assert context.severity == ErrorSeverity.WARNING
        assert context.recovery_strategy == RecoveryStrategy.RETRY_WITH_FALLBACK
    
    def test_classify_unknown_error_type(self):
        """Test classification of unknown error types."""
        error = Exception("Unknown error")
        context = self.classifier.classify(error)
        
        assert context.error_type == "Exception"
        assert context.category == ErrorCategory.UNKNOWN_ERROR
        assert context.severity == ErrorSeverity.ERROR
        assert context.recovery_strategy == RecoveryStrategy.RETRY
    
    def test_classify_by_message_content(self):
        """Test classification by error message content."""
        error = Exception("Precision error in quantum computation")
        context = self.classifier.classify(error)
        
        assert context.category == ErrorCategory.QUANTUM_PRECISION_ERROR
        assert context.numerical_precision == EPSILON_TOLERANCE
    
    def test_classify_with_existing_context(self):
        """Test classification with existing context."""
        existing_context = ErrorContext(
            error_type="CustomError",
            retry_count=3
        )
        
        error = ValueError("Invalid input")
        context = self.classifier.classify(error, existing_context)
        
        assert context.error_type == "ValueError"
        assert context.retry_count == 3
        # Should escalate severity due to retry count
        assert context.severity == ErrorSeverity.CRITICAL


class TestRetryConfig:
    """Test retry configuration."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = RetryConfig(
            max_attempts=3,
            base_delay=1.0,
            max_delay=10.0,
            exponential_base=2.0,
            jitter=True
        )
    
    def test_retry_config_initialization(self):
        """Test retry config initialization."""
        assert self.config.max_attempts == 3
        assert self.config.base_delay == 1.0
        assert self.config.max_delay == 10.0
        assert self.config.exponential_base == 2.0
        assert self.config.jitter is True
    
    def test_get_delay_calculation(self):
        """Test delay calculation."""
        # First attempt
        delay = self.config.get_delay(1)
        assert delay == 0.0
        
        # Second attempt
        delay = self.config.get_delay(2)
        assert 0.8 <= delay <= 1.2  # With jitter
        
        # Third attempt
        delay = self.config.get_delay(3)
        assert 1.6 <= delay <= 2.4  # 2x base with jitter
    
    def test_should_retry_logic(self):
        """Test retry decision logic."""
        error = ValueError("Test error")
        context = ErrorContext(
            error_type="ValueError",
            category=ErrorCategory.VALIDATION_ERROR
        )
        
        # Should retry for validation error
        assert self.config.should_retry(error, 1, context) is True
        assert self.config.should_retry(error, 2, context) is True
        assert self.config.should_retry(error, 3, context) is False  # Max attempts
        
        # Should not retry for fatal errors
        fatal_context = ErrorContext(
            error_type="PermissionError",
            category=ErrorCategory.PERMISSION_ERROR
        )
        assert self.config.should_retry(error, 1, fatal_context) is False
    
    def test_quantum_precision_retry_logic(self):
        """Test quantum precision specific retry logic."""
        error = Exception("Quantum precision error")
        context = ErrorContext(
            error_type="Exception",
            category=ErrorCategory.QUANTUM_PRECISION_ERROR
        )
        
        # Should be more conservative with precision errors
        assert self.config.should_retry(error, 1, context) is True
        assert self.config.should_retry(error, 2, context) is True
        assert self.config.should_retry(error, 3, context) is False  # Max 2 for precision


class TestCircuitBreaker:
    """Test circuit breaker pattern."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=3,
            timeout_seconds=1.0
        )
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_initialization(self):
        """Test circuit breaker initialization."""
        assert self.circuit_breaker.failure_threshold == 3
        assert self.circuit_breaker.timeout_seconds == 1.0
        assert self.circuit_breaker.state == 'closed'
        assert self.circuit_breaker.failure_count == 0
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_success(self):
        """Test circuit breaker with successful operations."""
        @self.circuit_breaker
        async def successful_operation():
            return "success"
        
        # Should work normally when closed
        result = await successful_operation()
        assert result == "success"
        assert self.circuit_breaker.state == 'closed'
        assert self.circuit_breaker.failure_count == 0
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_failure(self):
        """Test circuit breaker with failing operations."""
        @self.circuit_breaker
        async def failing_operation():
            raise ValueError("Test error")
        
        # Should fail and increment failure count
        with pytest.raises(ValueError):
            await failing_operation()
        
        assert self.circuit_breaker.failure_count == 1
        assert self.circuit_breaker.state == 'closed'
        
        # After threshold failures, should open
        for _ in range(2):
            with pytest.raises(ValueError):
                await failing_operation()
        
        assert self.circuit_breaker.failure_count == 3
        assert self.circuit_breaker.state == 'open'
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_open_state(self):
        """Test circuit breaker in open state."""
        # Open the circuit breaker
        self.circuit_breaker.state = 'open'
        self.circuit_breaker.failure_count = 3
        self.circuit_breaker.last_failure_time = time.time()
        
        @self.circuit_breaker
        async def any_operation():
            return "should not execute"
        
        # Should raise error when open
        with pytest.raises(QuantumAudioError):
            await any_operation()
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_half_open(self):
        """Test circuit breaker in half-open state."""
        # Set to half-open
        self.circuit_breaker.state = 'half_open'
        self.circuit_breaker.failure_count = 3
        
        @self.circuit_breaker
        async def successful_operation():
            return "success"
        
        # Should work and close circuit
        result = await successful_operation()
        assert result == "success"
        assert self.circuit_breaker.state == 'closed'
        assert self.circuit_breaker.failure_count == 0
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_timeout_reset(self):
        """Test circuit breaker timeout reset."""
        # Open the circuit breaker
        self.circuit_breaker.state = 'open'
        self.circuit_breaker.failure_count = 3
        self.circuit_breaker.last_failure_time = time.time() - 2.0  # Old failure
        
        @self.circuit_breaker
        async def any_operation():
            return "should work after timeout"
        
        # Should transition to half-open after timeout
        result = await any_operation()
        assert result == "should work after timeout"
        assert self.circuit_breaker.state == 'closed'


class TestErrorHealingEngine:
    """Test comprehensive error healing engine."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.engine = ErrorHealingEngine(
            retry_config=RetryConfig(max_attempts=2),
            enable_circuit_breaker=True
        )
    
    @pytest.mark.asyncio
    async def test_engine_initialization(self):
        """Test engine initialization."""
        assert self.engine.retry_config is not None
        assert self.engine.enable_circuit_breaker is True
        assert len(self.engine.error_history) == 0
        assert len(self.engine.error_counts) == 0
    
    @pytest.mark.asyncio
    async def test_register_fallback_strategy(self):
        """Test fallback strategy registration."""
        async def test_fallback(*args, **kwargs):
            return {"fallback": True}
        
        self.engine.register_fallback_strategy(
            ErrorCategory.VALIDATION_ERROR,
            test_fallback
        )
        
        assert len(self.engine.fallback_strategies[ErrorCategory.VALIDATION_ERROR]) == 1
    
    @pytest.mark.asyncio
    async def test_register_recovery_action(self):
        """Test recovery action registration."""
        async def test_action(context, phase):
            return True
        
        self.engine.register_recovery_action(
            ErrorCategory.MEMORY_ERROR,
            test_action
        )
        
        assert len(self.engine.recovery_actions[ErrorCategory.MEMORY_ERROR]) == 1
    
    @pytest.mark.asyncio
    async def test_heal_error_simple_retry(self):
        """Test simple error healing with retry."""
        call_count = 0
        
        async def failing_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("Temporary error")
            return "success"
        
        error = ValueError("Temporary error")
        result = await self.engine.heal_error(error, failing_operation)
        
        assert result == "success"
        assert call_count == 2
        assert len(self.engine.error_history) == 1
    
    @pytest.mark.asyncio
    async def test_heal_error_with_fallback(self):
        """Test error healing with fallback strategy."""
        async def failing_operation():
            raise ValueError("Permanent error")
        
        async def fallback_strategy(*args, **kwargs):
            return {"fallback": True}
        
        self.engine.register_fallback_strategy(
            ErrorCategory.VALIDATION_ERROR,
            fallback_strategy
        )
        
        error = ValueError("Permanent error")
        result = await self.engine.heal_error(error, failing_operation)
        
        assert result == {"fallback": True}
        assert len(self.engine.error_history) == 1
    
    @pytest.mark.asyncio
    async def test_heal_error_circuit_breaker(self):
        """Test error healing with circuit breaker."""
        async def failing_operation():
            raise ValueError("Circuit breaker error")
        
        error = ValueError("Circuit breaker error")
        
        # First failure
        with pytest.raises(QuantumAudioError):
            await self.engine.heal_error(error, failing_operation)
        
        # Second failure
        with pytest.raises(QuantumAudioError):
            await self.engine.heal_error(error, failing_operation)
        
        # Third failure should trigger circuit breaker
        with pytest.raises(QuantumAudioError):
            await self.engine.heal_error(error, failing_operation)
    
    @pytest.mark.asyncio
    async def test_heal_error_graceful_degradation(self):
        """Test error healing with graceful degradation."""
        async def memory_intensive_operation(batch_size=100):
            if batch_size > 50:
                raise MemoryError("Out of memory")
            return "success"
        
        error = MemoryError("Out of memory")
        
        # Should apply graceful degradation
        result = await self.engine.heal_error(error, memory_intensive_operation)
        
        # Should have attempted recovery
        assert result == "success"
        assert len(self.engine.error_history) == 1
    
    @pytest.mark.asyncio
    async def test_heal_error_escalation(self):
        """Test error healing with escalation."""
        async def critical_operation():
            raise PermissionError("Access denied")
        
        error = PermissionError("Access denied")
        
        # Should escalate critical errors
        with pytest.raises(QuantumAudioError):
            await self.engine.heal_error(error, critical_operation)
        
        # Should have escalated
        assert len(self.engine.error_history) == 1
    
    @pytest.mark.asyncio
    async def test_get_healing_dashboard(self):
        """Test healing dashboard generation."""
        # Perform some operations to generate data
        async def test_operation():
            raise ValueError("Test error")
        
        error = ValueError("Test error")
        
        try:
            await self.engine.heal_error(error, test_operation)
        except QuantumAudioError:
            pass
        
        dashboard = await self.engine.get_healing_dashboard()
        
        assert 'system_health' in dashboard
        assert 'error_statistics' in dashboard
        assert 'recovery_performance' in dashboard
        assert 'circuit_breaker_status' in dashboard
    
    @pytest.mark.asyncio
    async def test_shutdown(self):
        """Test engine shutdown."""
        # Should not raise any exceptions
        await self.engine.shutdown()


class TestQuantumErrorHealingDecorator:
    """Test quantum error healing decorator."""
    
    @pytest.mark.asyncio
    async def test_decorator_success(self):
        """Test decorator with successful operation."""
        @quantum_error_healing()
        async def successful_operation():
            return "success"
        
        result = await successful_operation()
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_decorator_with_healing(self):
        """Test decorator with error healing."""
        call_count = 0
        
        @quantum_error_healing()
        async def failing_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("Temporary error")
            return "success"
        
        result = await failing_operation()
        assert result == "success"
        assert call_count == 2
    
    @pytest.mark.asyncio
    async def test_decorator_with_fallback(self):
        """Test decorator with fallback result."""
        @quantum_error_healing(fallback_result={"error": "fallback"})
        async def always_failing_operation():
            raise ValueError("Permanent error")
        
        result = await always_failing_operation()
        assert result == {"error": "fallback"}
    
    @pytest.mark.asyncio
    async def test_decorator_with_custom_engine(self):
        """Test decorator with custom healing engine."""
        engine = ErrorHealingEngine()
        
        async def custom_fallback(*args, **kwargs):
            return {"custom": "fallback"}
        
        engine.register_fallback_strategy(
            ErrorCategory.VALIDATION_ERROR,
            custom_fallback
        )
        
        @quantum_error_healing(engine=engine)
        async def failing_operation():
            raise ValueError("Validation error")
        
        result = await failing_operation()
        assert result == {"custom": "fallback"}


class TestQuantumAudioError:
    """Test quantum audio error exceptions."""
    
    def test_quantum_audio_error_initialization(self):
        """Test quantum audio error initialization."""
        context = ErrorContext(
            error_type="TestError",
            error_message="Test error message"
        )
        
        error = QuantumAudioError(
            message="Test error",
            context=context
        )
        
        assert error.message == "Test error"
        assert error.context is context
        assert error.context.error_message == "Test error"
        assert error.context.error_type == "TestError"
    
    def test_quantum_audio_error_without_context(self):
        """Test quantum audio error without context."""
        error = QuantumAudioError("Test error")
        
        assert error.message == "Test error"
        assert error.context is not None
        assert error.context.error_message == "Test error"
        assert error.context.error_type == "QuantumAudioError"
    
    def test_quantum_audio_error_with_cause(self):
        """Test quantum audio error with cause."""
        original_error = ValueError("Original error")
        error = QuantumAudioError(
            message="Wrapped error",
            cause=original_error
        )
        
        assert error.cause is original_error
        assert str(original_error) in str(error)


class TestIntegration:
    """Integration tests for error healing framework."""
    
    @pytest.mark.asyncio
    async def test_full_error_healing_workflow(self):
        """Test complete error healing workflow."""
        engine = ErrorHealingEngine(
            retry_config=RetryConfig(max_attempts=3),
            enable_circuit_breaker=True
        )
        
        # Register custom strategies
        async def audio_fallback(*args, **kwargs):
            return {"audio_processed": False, "fallback_used": True}
        
        async def memory_recovery(context, phase):
            if phase == 'pre_retry':
                return True  # Simulate cache clearing
            return False
        
        engine.register_fallback_strategy(
            ErrorCategory.ALGORITHM_FAILURE,
            audio_fallback
        )
        
        engine.register_recovery_action(
            ErrorCategory.MEMORY_ERROR,
            memory_recovery
        )
        
        # Test different error scenarios
        scenarios = [
            (ValueError("Validation error"), ErrorCategory.VALIDATION_ERROR),
            (MemoryError("Memory error"), ErrorCategory.MEMORY_ERROR),
            (Exception("Algorithm error"), ErrorCategory.ALGORITHM_FAILURE),
        ]
        
        for error, expected_category in scenarios:
            async def test_operation():
                raise error
            
            try:
                result = await engine.heal_error(error, test_operation)
                # Should have been handled by healing strategies
                assert result is not None
            except QuantumAudioError:
                # Some errors should escalate
                pass
        
        # Check that errors were recorded
        assert len(engine.error_history) == 3
        
        # Get dashboard
        dashboard = await engine.get_healing_dashboard()
        assert dashboard['error_statistics']['total_errors'] == 3
        
        await engine.shutdown()
    
    @pytest.mark.asyncio
    async def test_concurrent_error_healing(self):
        """Test concurrent error healing operations."""
        engine = ErrorHealingEngine()
        
        async def failing_operation(operation_id):
            if operation_id % 2 == 0:
                raise ValueError(f"Error in operation {operation_id}")
            return f"Success {operation_id}"
        
        # Create multiple operations
        operations = []
        for i in range(10):
            error = ValueError(f"Error in operation {i}") if i % 2 == 0 else None
            if error:
                operations.append(engine.heal_error(error, lambda i=i: failing_operation(i)))
            else:
                operations.append(failing_operation(i))
        
        # Run concurrently
        results = await asyncio.gather(*operations, return_exceptions=True)
        
        # Validate results
        success_count = sum(1 for r in results if isinstance(r, str))
        error_count = sum(1 for r in results if isinstance(r, Exception))
        
        assert success_count == 5  # Half should succeed
        assert error_count == 5   # Half should fail
        
        await engine.shutdown()


if __name__ == "__main__":
    pytest.main([__file__, "-v"]) 