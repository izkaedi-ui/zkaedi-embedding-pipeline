#!/usr/bin/env python3
"""
Universal Faucet Demo
=====================

Quick demo of the universal faucet system with real-time metrics and visualization.
"""

import asyncio
import time
import json
from datetime import datetime
from simulate import FaucetSimulator


async def quick_demo():
    """Run a quick demo of the faucet system."""
    print("🎬 Universal Faucet Demo")
    print("=" * 40)
    print("Simulating 2 hours with 50 users...")
    print("Includes Sepolia network attack scenario")
    print()
    
    # Create simulator with shorter duration for demo
    simulator = FaucetSimulator(duration_hours=2, users_count=50)
    
    # Run simulation
    await simulator.run_simulation()
    
    # Generate report
    report = simulator.generate_report()
    
    # Show key insights
    print("\n🔍 Key Insights:")
    print("-" * 20)
    
    # Success rate analysis
    success_rate = report["success_rate"]
    if success_rate > 0.8:
        print("✅ High success rate - system performing well")
    elif success_rate > 0.6:
        print("⚠️  Moderate success rate - some issues detected")
    else:
        print("❌ Low success rate - system under stress")
    
    # Abuse detection
    abuse_count = report["abuse_detections"]
    if abuse_count > 0:
        print(f"🚨 {abuse_count} abuse patterns detected and blocked")
    else:
        print("✅ No abuse patterns detected")
    
    # Network analysis
    sepolia_claims = [c for c in report["claims_history"] if c.get("network") == "sepolia"]
    goerli_claims = [c for c in report["claims_history"] if c.get("network") == "goerli"]
    
    print(f"🌐 Sepolia: {len(sepolia_claims)} claims")
    print(f"🌐 Goerli: {len(goerli_claims)} claims")
    
    # Rank-logic effectiveness
    if report["rank_history"]:
        avg_rank = sum(r["rank"] for r in report["rank_history"]) / len(report["rank_history"])
        print(f"🧠 Average user rank: {avg_rank:.1f}/100")
    
    print("\n📊 Demo completed! Check 'simulation_results.png' for visualizations.")


async def interactive_demo():
    """Interactive demo with user input."""
    print("🎮 Interactive Faucet Demo")
    print("=" * 40)
    
    # Get user preferences
    duration = input("Simulation duration (hours) [2]: ").strip() or "2"
    users = input("Number of users [50]: ").strip() or "50"
    
    try:
        duration = int(duration)
        users = int(users)
    except ValueError:
        print("❌ Invalid input, using defaults")
        duration = 2
        users = 50
    
    print(f"\n🚀 Starting simulation with {users} users for {duration} hours...")
    
    # Create and run simulator
    simulator = FaucetSimulator(duration_hours=duration, users_count=users)
    
    # Run with progress updates
    start_time = time.time()
    while time.time() < simulator.end_time:
        await simulator.run_simulation()
        
        # Show real-time stats
        elapsed = (time.time() - start_time) / 3600
        if elapsed > 0:
            print(f"⏱️  Elapsed: {elapsed:.1f}h | Claims: {len(simulator.claims_history)}")
        
        await asyncio.sleep(0.1)  # Faster for demo
    
    # Final report
    report = simulator.generate_report()
    
    print("\n🎯 Demo Results:")
    print(f"   Total Claims: {report['total_claims']}")
    print(f"   Success Rate: {report['success_rate']:.1%}")
    print(f"   Abuse Detections: {len(report['abuse_detections'])}")
    
    return report


def show_system_capabilities():
    """Show system capabilities and features."""
    print("🔧 Universal Faucet System Capabilities")
    print("=" * 50)
    
    capabilities = [
        "✅ Multi-network support (Sepolia, Goerli, Local)",
        "✅ Rank-logic algorithm for intelligent distribution",
        "✅ Real-time abuse detection and prevention",
        "✅ Adaptive cooldown periods based on user reputation",
        "✅ Network health monitoring and automatic failover",
        "✅ Comprehensive API with signature verification",
        "✅ Docker and Kubernetes deployment support",
        "✅ Real-time metrics and visualization",
        "✅ Smart contract with configurable parameters",
        "✅ Production-ready security features"
    ]
    
    for capability in capabilities:
        print(capability)
    
    print("\n🎯 Key Features:")
    print("• Hierarchical response function for adaptive control")
    print("• Dynamic rank-based token distribution")
    print("• Network congestion detection and response")
    print("• User behavior pattern recognition")
    print("• Comprehensive monitoring and alerting")


async def main():
    """Main demo runner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Universal Faucet Demo")
    parser.add_argument("--mode", choices=["quick", "interactive", "capabilities"], 
                       default="quick", help="Demo mode")
    parser.add_argument("--duration", type=int, default=2, help="Simulation duration")
    parser.add_argument("--users", type=int, default=50, help="Number of users")
    
    args = parser.parse_args()
    
    if args.mode == "quick":
        await quick_demo()
    elif args.mode == "interactive":
        await interactive_demo()
    elif args.mode == "capabilities":
        show_system_capabilities()
    
    print("\n🎉 Demo completed! Check the generated files:")
    print("   • simulation_results.png - Visualizations")
    print("   • simulation_results.json - Detailed data")
    print("   • test_faucet.py - Run comprehensive tests")


if __name__ == "__main__":
    asyncio.run(main()) 