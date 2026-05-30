# ⚡ Universal Faucet - Cascade Circuit Breaker Guide

## Overview

The **Cascade Circuit Breaker System** provides advanced failure prevention with adaptive thresholds, cascading fallbacks, recovery coordination, bulkheads, hedging, and comprehensive observability. It prevents runaway failures while enabling graceful degradation.

## 🎯 Key Features

### **Adaptive Circuit Breaker**

- **Dynamic thresholds** - Adjusts based on latency and health scores
- **Health scoring** - Real-time performance evaluation
- **State management** - Closed, Open, Half-Open, Isolated states
- **Probe operations** - Controlled testing during recovery
- **Early cascade detection** - Preemptive fallback triggers

### **Cascade Circuit Breaker Patterns**

- **Circuit-breaker cascade guard** - Breaker stops failure from cascading
- **Cascade-aware circuit breaker** - Breaker logic understands downstream cascades
- **Cascade failure prevention via circuit breaking** - Prevents amplification
- **Cascading fallback after circuit open** - Tiered fallback when breaker opens
- **Controlled cascade on recovery** - Reverse cascade when breaker closes
- **Circuit-breaker protected cascade** - All operations protected by breakers
- **Cascade isolation with circuit breakers** - Resource isolation per cascade path
- **Trigger cascade mitigation** - Controlled cascade when breaker trips
- **Cascade suppression on open** - Stop propagation while circuit is open
- **Cascade retry gating** - Only allow retries after circuit permits

### **Advanced Features**

- **Bulkheads** - Resource isolation to prevent cascade contamination
- **Hedging** - Parallel fallback requests for low-latency critical calls
- **Adaptive delays** - Intelligent backoff between fallback tiers
- **Trace enrichment** - Complete cascade chain tracking
- **Health score fusion** - Multiple signals for intelligent decisions

## 🏗️ Architecture

### **Core Components**

#### **1. AdaptiveCircuitBreaker**

```python
breaker = AdaptiveCircuitBreaker(
    window_size=60,           # Time window for metrics
    failure_threshold=0.2,    # Base failure rate threshold
    min_calls=50,            # Minimum calls before evaluation
    reset_timeout=5,         # Seconds before half-open
    name="claim_breaker"     # Breaker identifier
)
```

#### **2. CascadeCircuitBreaker**

```python
cascade_breaker = CascadeCircuitBreaker(
    max_cascade_depth=5,     # Maximum fallback depth
    enable_hedging=True,     # Enable hedging for critical calls
    enable_bulkheads=True    # Enable resource isolation
)
```

#### **3. CascadeContext**

```python
context = CascadeContext(
    request_id="req_123",
    operation="claim_tokens",
    cascade_id="cascade_1234567890",
    trace_chain=[],
    breaker_state=BreakerState.CLOSED,
    tier_history=[],
    latency_history=[],
    error_history=[],
    recovery_attempted=False,
    max_depth=5,
    current_depth=0
)
```

#### **4. BreakerState Enum**

```python
class BreakerState(Enum):
    CLOSED = "closed"        # Normal operation
    OPEN = "open"           # Circuit open, use fallbacks
    HALF_OPEN = "half_open" # Testing recovery
    ISOLATED = "isolated"   # Manual isolation
```

## 🚀 Usage Patterns

### **1. Basic Cascade Circuit Breaker**

```python
# Execute with cascade circuit breaker protection
result = await cascade_breaker.cascade_with_breaker(
    primary_operation=primary_claim_operation,
    fallback_operations=[
        secondary_claim_operation,
        tertiary_claim_operation,
        emergency_claim_operation,
        degraded_claim_operation
    ],
    breaker_name="claim_breaker",
    input_data={"wallet": wallet, "network": network},
    context=context
)
```

### **2. Circuit Breaker Protected Operations**

```python
# Primary operation with full validation
async def primary_claim_operation(input_data):
    wallet = input_data["wallet"]
    network = input_data["network"]
    
    # Full validation
    if not wallet.startswith("0x"):
        raise ValueError("Invalid wallet format")
    
    # Verify signature, check eligibility, execute claim
    return {"success": True, "amount": "0.01 ETH", "source": "primary"}

# Secondary operation with reduced validation
async def secondary_claim_operation(input_data):
    wallet = input_data["wallet"]
    network = input_data["network"]
    
    # Reduced validation for secondary tier
    if not wallet.startswith("0x"):
        raise ValueError("Invalid wallet format")
    
    return {"success": True, "amount": "0.005 ETH", "source": "secondary"}

# Tertiary operation with minimal validation
async def tertiary_claim_operation(input_data):
    wallet = input_data["wallet"]
    network = input_data["network"]
    
    # Minimal validation for tertiary tier
    if len(wallet) < 10:
        raise ValueError("Wallet too short")
    
    return {"success": True, "amount": "0.001 ETH", "source": "tertiary"}

# Emergency operation with emergency procedures
async def emergency_claim_operation(input_data):
    wallet = input_data["wallet"]
    network = input_data["network"]
    
    # Emergency procedures - no validation
    return {"success": True, "amount": "0.0001 ETH", "source": "emergency"}

# Degraded operation - return cached/fallback data
async def degraded_claim_operation(input_data):
    wallet = input_data["wallet"]
    network = input_data["network"]
    
    # Return cached/fallback data
    return {
        "success": False,
        "error": "Service degraded",
        "source": "degraded",
        "message": "Using cached data due to system issues"
    }
```

### **3. Bulkhead Resource Isolation**

```python
# Create bulkheads for resource isolation
cascade_breaker.create_bulkhead("claim_operations", max_concurrent=10)
cascade_breaker.create_bulkhead("fallback_operations", max_concurrent=5)
cascade_breaker.create_bulkhead("validation_operations", max_concurrent=3)

# Use bulkhead context for operations
async with cascade_breaker.bulkhead_context("claim_operations"):
    result = await cascade_breaker.cascade_with_breaker(
        primary_operation=primary_claim_operation,
        fallback_operations=[...],
        breaker_name="claim_breaker",
        input_data=input_data,
        context=context
    )
```

### **4. Reverse Cascade Recovery**

```python
# Attempt reverse cascade recovery when primary becomes healthy
recovery_success = await cascade_breaker.reverse_cascade_recovery(context)

if recovery_success:
    print("Reverse cascade recovery successful")
else:
    print("Reverse cascade recovery failed - primary still unhealthy")
```

## 📊 Circuit Breaker Configuration

### **Breaker Characteristics**

| State | Description | Behavior |
|-------|-------------|----------|
| **CLOSED** | Normal operation | Allow all operations |
| **OPEN** | Circuit open | Use fallbacks, no primary calls |
| **HALF_OPEN** | Testing recovery | Allow controlled probe |
| **ISOLATED** | Manual isolation | No operations allowed |

### **Adaptive Threshold Calculation**

```python
def calculate_adaptive_threshold(avg_latency: float) -> float:
    base_threshold = self.failure_threshold
    
    # Adjust based on latency spikes
    if avg_latency > 1.5 * baseline_latency:
        base_threshold *= 0.8  # More conservative
    
    # Adjust based on health score
    health_factor = max(0.5, min(1.5, self.health_score))
    base_threshold *= health_factor
    
    return base_threshold
```

### **Health Score Calculation**

```python
def update_health_score():
    recent_history = self.history[-10:]  # Last 10 operations
    success_rate = sum(1 for _, success, _ in recent_history if success) / len(recent_history)
    avg_latency = sum(lat for _, _, lat in recent_history) / len(recent_history)
    
    # Calculate health score (0.0 to 1.0)
    latency_score = max(0.0, 1.0 - (avg_latency / 5.0))  # Normalize latency
    self.health_score = (success_rate * 0.7) + (latency_score * 0.3)
```

## 🎯 Best Practices

### **1. Breaker Before Cascade**

```python
# Place circuit breaker at the head of cascade chain
def cascade_with_breaker_protection():
    breaker = get_or_create_breaker("primary")
    
    if not breaker.allow():
        # Circuit open - use fallbacks immediately
        return apply_fallbacks(fallbacks, input_data, "breaker_open")
    
    try:
        result = primary_operation(input_data)
        breaker.record(success=True, latency=latency)
        return result
    except Exception as e:
        breaker.record(success=False, latency=latency)
        return apply_fallbacks(fallbacks, input_data, "primary_failure")
```

### **2. Fallback Cascade on Open**

```python
# When breaker opens, trigger predefined fallback cascade
def trigger_fallback_cascade_on_open():
    fallback_tiers = [
        ("secondary", secondary_operation),
        ("tertiary", tertiary_operation),
        ("emergency", emergency_operation),
        ("degraded", degraded_operation)
    ]
    
    for tier_name, fallback_operation in fallback_tiers:
        try:
            result = fallback_operation(input_data)
            log(f"Fallback tier {tier_name} engaged via cascade")
            return result
        except Exception as e:
            continue
    
    return create_emergency_result()
```

### **3. Backoff + Gated Retries**

```python
# Use circuit breaker to gate retries
def cascade_retry_with_breaker():
    breaker = get_or_create_breaker("retry_breaker")
    
    for attempt in range(max_retries):
        if not breaker.allow():
            # Circuit open - no more retries
            break
        
        try:
            result = operation(input_data)
            breaker.record(success=True, latency=latency)
            return result
        except Exception as e:
            breaker.record(success=False, latency=latency)
            wait_time = backoff_factor ** attempt
            await asyncio.sleep(wait_time)
    
    return apply_fallbacks(fallbacks, input_data, "retry_exhausted")
```

### **4. Context Enrichment**

```python
# Enrich context at each cascade stage
def enrich_cascade_context(context, stage_name, breaker_state):
    context.trace_chain.extend([
        f"{stage_name}_attempted",
        f"breaker_state:{breaker_state.value}",
        f"health_score:{breaker_state.health_score}"
    ])
    
    context.context_data.update({
        "stage": stage_name,
        "breaker_state": breaker_state.value,
        "health_score": breaker_state.health_score,
        "timestamp": time.time()
    })
```

### **5. Reverse Cascade on Close**

```python
# When circuit closes, carefully cascade restoration
def reverse_cascade_on_close():
    breaker = get_or_create_breaker("primary")
    
    if breaker.state == BreakerState.CLOSED and breaker.health_score > 0.7:
        # Primary is healthy - attempt reverse cascade
        for tier in reversed(fallback_tiers):
            try:
                # Test each tier before promoting
                test_result = test_tier_health(tier)
                if test_result.success:
                    promote_to_tier(tier)
                    log(f"Reverse cascade: promoted to {tier}")
                else:
                    break
            except Exception as e:
                log(f"Reverse cascade failed at {tier}: {e}")
                break
```

### **6. Cascade Guard Depth**

```python
# Combine with depth limits for cascade control
def cascade_guard_depth():
    if context.current_depth >= context.max_depth:
        log("Cascade depth limit reached - stopping propagation")
        return create_guarded_result(context)
    
    if breaker.state == BreakerState.OPEN and context.current_depth > 2:
        log("Circuit open and deep cascade - applying guard")
        return create_guarded_result(context)
```

### **7. Metric Coupling**

```python
# Emit metrics for observability
def emit_cascade_metrics(event_name, context, additional_data):
    metrics = {
        "event": event_name,
        "cascade_id": context.cascade_id,
        "breaker_state": context.breaker_state.value,
        "health_score": context.health_score,
        "timestamp": time.time(),
        "trace_chain": context.trace_chain,
        **additional_data
    }
    
    emit_metric(event_name, metrics)
```

## 📈 Monitoring & Observability

### **Cascade Events**

```python
# Track cascade events for observability
cascade_events = [
    CascadeEvent.CASCADE_STARTED,
    CascadeEvent.BREAKER_OPENED,
    CascadeEvent.BREAKER_CLOSED,
    CascadeEvent.FALLBACK_TIER_ENGAGED,
    CascadeEvent.PROBE_ATTEMPTED,
    CascadeEvent.REVERSE_CASCADE,
    CascadeEvent.CASCADE_EXHAUSTED,
    CascadeEvent.EARLY_CASCADE,
    CascadeEvent.SHORT_CIRCUITED
]
```

### **Circuit Breaker Metrics**

```python
# Get comprehensive circuit breaker metrics
def get_circuit_breaker_metrics():
    metrics = cascade_breaker.get_cascade_metrics()
    
    return {
        "total_operations": metrics["total_operations"],
        "breaker_states": metrics["breaker_states"],
        "health_scores": metrics["health_scores"],
        "bulkhead_usage": metrics["bulkhead_usage"],
        "success_by_tier": metrics["success_by_tier"]
    }
```

### **Performance Monitoring**

```python
# Monitor circuit breaker performance
def monitor_circuit_breaker_performance():
    metrics = get_circuit_breaker_metrics()
    
    # Check breaker health
    for breaker_name, health_score in metrics["health_scores"].items():
        if health_score < 0.5:
            alert(f"Circuit breaker {breaker_name} health score low: {health_score}")
    
    # Check bulkhead utilization
    for bulkhead_name, usage in metrics["bulkhead_usage"].items():
        utilization = usage["current"] / usage["max_concurrent"]
        if utilization > 0.8:
            alert(f"Bulkhead {bulkhead_name} utilization high: {utilization}")
    
    # Check success rates
    for tier, success_count in metrics["success_by_tier"].items():
        if success_count < 10:  # Low success count
            alert(f"Tier {tier} has low success count: {success_count}")
```

## 🔄 Recovery Strategies

### **1. Reverse Cascade Recovery**

```python
async def reverse_cascade_recovery_strategy():
    """Attempt to restore primary path when healthy."""
    try:
        # Check if primary is healthy again
        primary_breaker = get_or_create_breaker("primary")
        if primary_breaker.state == BreakerState.CLOSED and primary_breaker.health_score > 0.7:
            # Restore primary path
            context.trace_chain.append("reverse_cascade_successful")
            emit_event(CascadeEvent.REVERSE_CASCADE, context, {"status": "successful"})
            return True
        else:
            # Primary still unhealthy
            context.trace_chain.append("reverse_cascade_failed")
            emit_event(CascadeEvent.REVERSE_CASCADE, context, {"status": "failed"})
            return False
    except Exception as e:
        context.trace_chain.append(f"reverse_cascade_error:{str(e)}")
        return False
```

### **2. Circuit Breaker Recovery**

```python
def circuit_breaker_recovery():
    """Recover from circuit breaker failures."""
    recovery_strategies = {
        "probe": attempt_probe_operation,
        "gradual": gradual_recovery_restoration,
        "circuit_reset": reset_circuit_breaker,
        "emergency": activate_emergency_mode
    }
    
    for strategy_name, strategy_func in recovery_strategies.items():
        try:
            result = strategy_func()
            if result.success:
                return result
        except Exception as e:
            continue
    
    return create_emergency_result()
```

### **3. Adaptive Recovery**

```python
def adaptive_recovery():
    """Adaptive recovery based on health signals."""
    health_signals = {
        "latency": measure_latency_trends(),
        "error_rate": calculate_error_rate(),
        "throughput": measure_throughput(),
        "resource_usage": measure_resource_usage()
    }
    
    # Calculate recovery confidence
    recovery_confidence = calculate_recovery_confidence(health_signals)
    
    if recovery_confidence > 0.8:
        # High confidence - attempt full recovery
        return attempt_full_recovery()
    elif recovery_confidence > 0.5:
        # Medium confidence - attempt partial recovery
        return attempt_partial_recovery()
    else:
        # Low confidence - stay in degraded mode
        return stay_degraded()
```

## 🛡️ Security Considerations

### **1. Circuit Breaker Security**

```python
def secure_circuit_breaker():
    """Secure circuit breaker implementation."""
    security_measures = {
        "input_validation": validate_breaker_input,
        "rate_limiting": apply_breaker_rate_limits,
        "authentication": verify_breaker_authentication,
        "authorization": check_breaker_authorization,
        "audit_logging": log_breaker_operations
    }
    
    for measure_name, measure_func in security_measures.items():
        measure_func()
```

### **2. Cascade Security**

```python
def secure_cascade_operations():
    """Secure cascade operations."""
    cascade_security = {
        "cascade_validation": validate_cascade_input,
        "cascade_rate_limiting": limit_cascade_triggers,
        "cascade_audit": audit_cascade_operations,
        "cascade_monitoring": monitor_cascade_health
    }
    
    return cascade_security
```

### **3. Bulkhead Security**

```python
def secure_bulkhead_operations():
    """Secure bulkhead resource management."""
    bulkhead_security = {
        "resource_validation": validate_bulkhead_resources,
        "resource_limiting": limit_bulkhead_usage,
        "resource_audit": audit_bulkhead_operations,
        "resource_monitoring": monitor_bulkhead_health
    }
    
    return bulkhead_security
```

## 🔧 Integration Examples

### **1. API Integration**

```python
@app.post("/claim")
async def claim_tokens(request: ClaimRequest):
    """Claim tokens with cascade circuit breaker protection."""
    context = CascadeContext(
        request_id=str(uuid.uuid4()),
        operation="claim_tokens",
        context_data={
            "wallet": request.wallet,
            "network": request.network
        }
    )
    
    # Execute with cascade circuit breaker
    async with cascade_breaker.bulkhead_context("claim_operations"):
        result = await cascade_breaker.cascade_with_breaker(
            primary_operation=primary_claim_operation,
            fallback_operations=[
                secondary_claim_operation,
                tertiary_claim_operation,
                emergency_claim_operation,
                degraded_claim_operation
            ],
            breaker_name="claim_breaker",
            input_data={
                "wallet": request.wallet,
                "network": request.network,
                "signature": request.signature,
                "message": request.message
            },
            context=context
        )
    
    return ClaimResponse(
        success=result.success,
        message="Tokens claimed successfully" if result.success else "Claim failed",
        data=result.data,
        tier=result.tier,
        breaker_state=result.breaker_state.value,
        latency=result.latency,
        trace_chain=result.trace_chain
    )
```

### **2. Bulkhead Integration**

```python
# Create bulkheads for different operation types
cascade_breaker.create_bulkhead("claim_operations", max_concurrent=10)
cascade_breaker.create_bulkhead("fallback_operations", max_concurrent=5)
cascade_breaker.create_bulkhead("validation_operations", max_concurrent=3)

# Use bulkhead context for operations
async with cascade_breaker.bulkhead_context("claim_operations"):
    result = await cascade_breaker.cascade_with_breaker(
        primary_operation=primary_claim_operation,
        fallback_operations=[...],
        breaker_name="claim_breaker",
        input_data=input_data,
        context=context
    )
```

### **3. Hedging Integration**

```python
# Enable hedging for critical operations
async def execute_with_hedging(fallback_operation, input_data, context):
    """Execute fallback with hedging for low-latency critical calls."""
    if cascade_breaker.enable_hedging:
        # Issue hedged request after short delay
        await asyncio.sleep(0.05)
    
    return await fallback_operation(input_data)
```

## 📊 Performance Optimization

### **1. Circuit Breaker Optimization**

```python
def optimize_circuit_breaker():
    """Optimize circuit breaker performance."""
    optimizations = {
        "threshold_tuning": tune_adaptive_thresholds,
        "health_scoring": optimize_health_scoring,
        "probe_optimization": optimize_probe_operations,
        "recovery_optimization": optimize_recovery_strategies
    }
    
    return optimizations
```

### **2. Cascade Optimization**

```python
def optimize_cascade_operations():
    """Optimize cascade operations."""
    cascade_optimizations = {
        "tier_ordering": order_tiers_by_cost,
        "fallback_optimization": optimize_fallback_operations,
        "context_caching": cache_cascade_context,
        "parallel_fallbacks": execute_parallel_fallbacks
    }
    
    return cascade_optimizations
```

### **3. Bulkhead Optimization**

```python
def optimize_bulkhead_operations():
    """Optimize bulkhead resource management."""
    bulkhead_optimizations = {
        "resource_allocation": optimize_resource_allocation,
        "concurrency_control": optimize_concurrency_control,
        "isolation_strategy": optimize_isolation_strategy,
        "monitoring_optimization": optimize_monitoring
    }
    
    return bulkhead_optimizations
```

## 🚨 Troubleshooting

### **Common Issues**

#### **1. Circuit Breaker Always Open**

```python
# Solution: Check health score and adjust thresholds
def fix_always_open_breaker():
    breaker = get_or_create_breaker("primary")
    
    # Check health score
    if breaker.health_score < 0.3:
        # Health is poor - investigate root cause
        investigate_health_issues()
    
    # Adjust thresholds
    breaker.failure_threshold *= 1.2  # More lenient
    breaker.reset_timeout *= 0.8      # Faster recovery
```

#### **2. Cascade Depth Exceeded**

```python
# Solution: Increase max_depth or optimize cascade chain
def fix_cascade_depth_exceeded():
    cascade_breaker.max_cascade_depth = 10  # Increase depth
    
    # Or optimize cascade chain
    optimize_fallback_chain()
```

#### **3. Bulkhead Exhaustion**

```python
# Solution: Increase bulkhead capacity or optimize resource usage
def fix_bulkhead_exhaustion():
    # Increase bulkhead capacity
    cascade_breaker.create_bulkhead("claim_operations", max_concurrent=20)
    
    # Or optimize resource usage
    optimize_resource_usage()
```

#### **4. Recovery Failures**

```python
# Solution: Check recovery conditions and adjust thresholds
def fix_recovery_failures():
    primary_breaker = get_or_create_breaker("primary")
    
    # Check recovery conditions
    if primary_breaker.state == BreakerState.CLOSED:
        # Primary is closed - check health score
        if primary_breaker.health_score < 0.7:
            # Health score too low for recovery
            wait_for_health_improvement()
        else:
            # Health is good - attempt recovery
            attempt_recovery()
```

### **Debug Mode**

```python
# Enable debug logging for circuit breaker
import logging
logging.basicConfig(level=logging.DEBUG)

# Debug circuit breaker
breaker.logger.setLevel(logging.DEBUG)
cascade_breaker.logger.setLevel(logging.DEBUG)
```

## 📈 Metrics & Monitoring

### **Key Metrics**

```python
# Monitor circuit breaker performance
def get_circuit_breaker_performance_metrics():
    metrics = cascade_breaker.get_cascade_metrics()
    
    return {
        "error_rate": metrics["total_operations"] / total_requests,
        "success_rate_by_tier": calculate_success_rates(metrics),
        "recovery_rate": metrics["recovery_attempts"] / metrics["total_operations"],
        "breaker_utilization": len(metrics["breaker_states"]) / total_possible_breakers,
        "bulkhead_utilization": calculate_bulkhead_utilization(metrics)
    }
```

### **Alerting**

```python
# Set up alerts for circuit breaker issues
def setup_circuit_breaker_alerts():
    metrics = get_circuit_breaker_performance_metrics()
    
    if metrics["error_rate"] > 0.1:
        alert("High circuit breaker error rate detected")
    
    if metrics["success_rate_by_tier"]["primary"] < 0.8:
        alert("Primary tier success rate below 80%")
    
    if metrics["breaker_utilization"] > 0.5:
        alert("High circuit breaker utilization")
    
    if metrics["bulkhead_utilization"] > 0.8:
        alert("High bulkhead utilization")
```

---

**⚡ Your Universal Faucet now has enterprise-grade cascade circuit breaker protection with adaptive thresholds, hedging, bulkheads, and comprehensive observability!**

The cascade circuit breaker system ensures robust failure prevention with intelligent recovery coordination and resource isolation. Follow this guide to implement advanced circuit breaker patterns and maintain system reliability.
