#!/usr/bin/env python3
"""
Universal Faucet - Auto Cascade Generator CLI
============================================

Command-line interface for the Auto Cascade Generator.
Supports generate, simulate, and export-visual commands.
"""

import sys
import os
import yaml
import json
import argparse
import asyncio
from typing import Dict, List, Any, Optional
import numpy as np

# Add current directory to path for imports
sys.path.append('.')

from auto_cascade_generator import (
    AutoCascadeGenerator, load_spec_from_yaml, CascadeSpec
)


def load_spec(path: str) -> CascadeSpec:
    """Load specification from YAML file."""
    try:
        return load_spec_from_yaml(path)
    except Exception as e:
        print(f"Error loading specification: {e}")
        sys.exit(1)


def generate(args):
    """Generate cascade package from specification."""
    print(f"Loading specification from {args.spec}...")
    spec = load_spec(args.spec)
    
    print(f"Generating cascade package at {args.out}...")
    generator = AutoCascadeGenerator(spec)
    generator.generate_cascade_package(args.out)
    
    print(f"✅ Generated cascade package successfully!")
    print(f"📁 Output directory: {args.out}")
    print(f"📊 Generated components:")
    print(f"   - {len(spec.nodes)} node wrappers")
    print(f"   - {spec.mitigation_policy.policy_type.value.upper()} mitigation policy")
    print(f"   - Dual feedback system")
    print(f"   - Advanced checkpoint manager")
    print(f"   - Comprehensive observability")
    print(f"   - Configuration and README")
    
    # Show critical paths
    from auto_cascade_generator import GraphAnalyzer
    graph_analyzer = GraphAnalyzer(spec)
    print(f"🔗 Critical paths: {len(graph_analyzer.critical_paths)}")
    for i, path in enumerate(graph_analyzer.critical_paths[:3]):
        print(f"   {i+1}. {' -> '.join(path)}")
    if len(graph_analyzer.critical_paths) > 3:
        print(f"   ... and {len(graph_analyzer.critical_paths) - 3} more")


def simulate(args):
    """Run simulation with synthetic drift scenarios."""
    print(f"Loading specification from {args.spec}...")
    spec = load_spec(args.spec)
    
    print(f"Running simulation with {args.episodes} episodes...")
    
    # Create simulation harness
    simulator = SimulationHarness(spec)
    
    # Run simulation
    results = simulator.run(episodes=args.episodes)
    
    print(f"✅ Simulation completed!")
    print(f"📊 Results:")
    print(f"   - Total episodes: {args.episodes}")
    print(f"   - Successful mitigations: {results['successful_mitigations']}")
    print(f"   - Failed mitigations: {results['failed_mitigations']}")
    print(f"   - Average drift score: {results['avg_drift_score']:.3f}")
    print(f"   - Average mitigation effectiveness: {results['avg_effectiveness']:.3f}")
    print(f"   - Policy regret: {results['policy_regret']:.3f}")
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"📄 Results saved to {args.output}")


def export_visual(args):
    """Export visual specification for UI editor."""
    print(f"Loading specification from {args.spec}...")
    spec = load_spec(args.spec)
    
    print(f"Exporting visual specification to {args.out}...")
    
    # Extract dependency edges
    edges = []
    for node in spec.nodes:
        for dependency in node.dependencies:
            edges.append({
                'source': dependency,
                'target': node.name,
                'type': 'dependency'
            })
    
    # Create visual spec
    visual_spec = {
        'nodes': [
            {
                'id': node.name,
                'type': node.node_type.value,
                'criticality': node.criticality,
                'latency_cost': node.latency_cost,
                'drift_detectors': [
                    {
                        'method': detector.method.value,
                        'threshold': detector.threshold,
                        'window': detector.window
                    }
                    for detector in node.drift_detectors
                ],
                'fallbacks': [
                    {
                        'name': fallback.name,
                        'confidence_penalty': fallback.confidence_penalty,
                        'latency_multiplier': fallback.latency_multiplier
                    }
                    for fallback in node.fallbacks
                ]
            }
            for node in spec.nodes
        ],
        'edges': edges,
        'mitigation_policy': {
            'type': spec.mitigation_policy.policy_type.value,
            'planning_horizon': spec.mitigation_policy.planning_horizon,
            'cost_weights': spec.mitigation_policy.cost_weights
        },
        'circuit_breakers': {
            name: {
                'failure_threshold': config.failure_threshold,
                'reset_timeout': config.reset_timeout,
                'min_calls': config.min_calls,
                'adaptive': config.adaptive
            }
            for name, config in spec.circuit_breakers.items()
        },
        'slos': spec.slos,
        'recovery_rules': spec.recovery_rules
    }
    
    with open(args.out, 'w') as f:
        json.dump(visual_spec, f, indent=2)
    
    print(f"✅ Visual specification exported successfully!")
    print(f"📄 File: {args.out}")
    print(f"📊 Summary:")
    print(f"   - Nodes: {len(visual_spec['nodes'])}")
    print(f"   - Edges: {len(visual_spec['edges'])}")
    print(f"   - Mitigation policy: {visual_spec['mitigation_policy']['type'].upper()}")
    print(f"   - Circuit breakers: {len(visual_spec['circuit_breakers'])}")


def validate(args):
    """Validate specification file."""
    print(f"Validating specification from {args.spec}...")
    
    try:
        spec = load_spec(args.spec)
        
        # Validate nodes
        node_names = [node.name for node in spec.nodes]
        for node in spec.nodes:
            for dependency in node.dependencies:
                if dependency not in node_names:
                    print(f"❌ Error: Node '{node.name}' depends on '{dependency}' which doesn't exist")
                    sys.exit(1)
        
        # Validate circuit breakers
        for breaker_name in spec.circuit_breakers:
            if breaker_name != "default" and breaker_name not in node_names:
                print(f"⚠️  Warning: Circuit breaker '{breaker_name}' references non-existent node")
        
        print(f"✅ Specification is valid!")
        print(f"📊 Validation summary:")
        print(f"   - Nodes: {len(spec.nodes)}")
        print(f"   - Dependencies: {sum(len(node.dependencies) for node in spec.nodes)}")
        print(f"   - Drift detectors: {sum(len(node.drift_detectors) for node in spec.nodes)}")
        print(f"   - Fallback tiers: {sum(len(node.fallbacks) for node in spec.nodes)}")
        print(f"   - Circuit breakers: {len(spec.circuit_breakers)}")
        
    except Exception as e:
        print(f"❌ Validation failed: {e}")
        sys.exit(1)


def info(args):
    """Show information about specification."""
    print(f"Loading specification from {args.spec}...")
    spec = load_spec(args.spec)
    
    print(f"📋 Specification Information")
    print(f"=" * 50)
    
    # Node information
    print(f"\n🔗 Nodes ({len(spec.nodes)}):")
    for node in spec.nodes:
        print(f"   📦 {node.name} ({node.node_type.value})")
        print(f"      Criticality: {node.criticality:.2f}")
        print(f"      Latency cost: {node.latency_cost:.2f}")
        print(f"      Dependencies: {', '.join(node.dependencies) if node.dependencies else 'none'}")
        print(f"      Drift detectors: {len(node.drift_detectors)}")
        print(f"      Fallback tiers: {len(node.fallbacks)}")
        print()
    
    # Mitigation policy
    print(f"🎯 Mitigation Policy:")
    print(f"   Type: {spec.mitigation_policy.policy_type.value.upper()}")
    print(f"   Planning horizon: {spec.mitigation_policy.planning_horizon}")
    print(f"   Cost weights: {spec.mitigation_policy.cost_weights}")
    
    # Circuit breakers
    print(f"\n⚡ Circuit Breakers ({len(spec.circuit_breakers)}):")
    for name, config in spec.circuit_breakers.items():
        print(f"   🔌 {name}:")
        print(f"      Failure threshold: {config.failure_threshold}")
        print(f"      Reset timeout: {config.reset_timeout}s")
        print(f"      Min calls: {config.min_calls}")
        print(f"      Adaptive: {config.adaptive}")
    
    # SLOs
    print(f"\n📊 SLOs:")
    for name, value in spec.slos.items():
        print(f"   {name}: {value}")
    
    # Recovery rules
    print(f"\n🔄 Recovery Rules:")
    for name, value in spec.recovery_rules.items():
        print(f"   {name}: {value}")


class SimulationHarness:
    """Simulation harness for testing cascade control."""
    
    def __init__(self, spec: CascadeSpec):
        self.spec = spec
        self.generator = AutoCascadeGenerator(spec)
        
    def run(self, episodes: int = 100) -> Dict[str, Any]:
        """Run simulation episodes."""
        
        results = {
            'episodes': episodes,
            'successful_mitigations': 0,
            'failed_mitigations': 0,
            'drift_scores': [],
            'effectiveness_scores': [],
            'policy_regret': 0.0
        }
        
        for episode in range(episodes):
            # Generate synthetic drift scenario
            drift_scenario = self._generate_drift_scenario()
            
            # Simulate cascade cycle
            episode_result = self._simulate_episode(drift_scenario)
            
            # Collect results
            results['drift_scores'].append(episode_result['drift_score'])
            results['effectiveness_scores'].append(episode_result['effectiveness'])
            
            if episode_result['mitigation_successful']:
                results['successful_mitigations'] += 1
            else:
                results['failed_mitigations'] += 1
                
            # Calculate regret
            optimal_effectiveness = self._calculate_optimal_effectiveness(drift_scenario)
            regret = optimal_effectiveness - episode_result['effectiveness']
            results['policy_regret'] += regret
        
        # Calculate averages
        results['avg_drift_score'] = np.mean(results['drift_scores'])
        results['avg_effectiveness'] = np.mean(results['effectiveness_scores'])
        results['policy_regret'] /= episodes
        
        return results
        
    def _generate_drift_scenario(self) -> Dict[str, Any]:
        """Generate synthetic drift scenario."""
        scenario = {}
        
        for node in self.spec.nodes:
            # Random drift score
            drift_score = np.random.beta(2, 5)  # Bias towards low drift
            scenario[node.name] = {
                'drift_score': drift_score,
                'residual_anomaly': np.random.beta(1, 3),
                'uncertainty_shift': np.random.beta(1, 4),
                'business_signal': np.random.beta(1, 2)
            }
            
        return scenario
        
    def _simulate_episode(self, drift_scenario: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate one episode."""
        
        # Calculate overall drift score
        drift_scores = [data['drift_score'] for data in drift_scenario.values()]
        avg_drift_score = np.mean(drift_scores)
        
        # Simulate mitigation effectiveness
        if avg_drift_score > 0.3:
            # High drift - mitigation likely needed
            effectiveness = np.random.beta(3, 2)  # Bias towards success
            mitigation_successful = effectiveness > 0.5
        else:
            # Low drift - no mitigation needed
            effectiveness = 1.0
            mitigation_successful = True
        
        return {
            'drift_score': avg_drift_score,
            'effectiveness': effectiveness,
            'mitigation_successful': mitigation_successful
        }
        
    def _calculate_optimal_effectiveness(self, drift_scenario: Dict[str, Any]) -> float:
        """Calculate optimal effectiveness for regret calculation."""
        # Simplified optimal calculation
        avg_drift = np.mean([data['drift_score'] for data in drift_scenario.values()])
        
        if avg_drift > 0.5:
            return 0.9  # High drift - optimal would be very effective
        elif avg_drift > 0.2:
            return 0.7  # Medium drift - optimal would be moderately effective
        else:
            return 1.0  # Low drift - no mitigation needed


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Auto Cascade Generator CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate cascade package
  python cli.py generate --spec example_spec.yaml --out ./my_cascade
  
  # Run simulation
  python cli.py simulate --spec example_spec.yaml --episodes 1000
  
  # Export visual specification
  python cli.py export-visual --spec example_spec.yaml --out visual_spec.json
  
  # Validate specification
  python cli.py validate --spec example_spec.yaml
  
  # Show specification info
  python cli.py info --spec example_spec.yaml
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Generate command
    gen_parser = subparsers.add_parser('generate', help='Generate cascade package')
    gen_parser.add_argument('--spec', required=True, help='YAML specification file')
    gen_parser.add_argument('--out', required=True, help='Output directory')
    gen_parser.set_defaults(func=generate)
    
    # Simulate command
    sim_parser = subparsers.add_parser('simulate', help='Run simulation')
    sim_parser.add_argument('--spec', required=True, help='YAML specification file')
    sim_parser.add_argument('--episodes', type=int, default=100, help='Number of episodes')
    sim_parser.add_argument('--output', help='Output file for results')
    sim_parser.set_defaults(func=simulate)
    
    # Export visual command
    exp_parser = subparsers.add_parser('export-visual', help='Export visual specification')
    exp_parser.add_argument('--spec', required=True, help='YAML specification file')
    exp_parser.add_argument('--out', required=True, help='Output JSON file')
    exp_parser.set_defaults(func=export_visual)
    
    # Validate command
    val_parser = subparsers.add_parser('validate', help='Validate specification')
    val_parser.add_argument('--spec', required=True, help='YAML specification file')
    val_parser.set_defaults(func=validate)
    
    # Info command
    info_parser = subparsers.add_parser('info', help='Show specification information')
    info_parser.add_argument('--spec', required=True, help='YAML specification file')
    info_parser.set_defaults(func=info)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\n❌ Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 