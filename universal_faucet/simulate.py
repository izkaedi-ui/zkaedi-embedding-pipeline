#!/usr/bin/env python3
"""
Universal Faucet Simulation
===========================

Comprehensive simulation of the universal faucet system with realistic scenarios
including network attacks, user behavior patterns, and rank-logic adaptation.
"""

import asyncio
import time
import json
import random
import numpy as np
from typing import Dict, List, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns

from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig
from src.faucet_controller import FaucetController, NetworkConfig


@dataclass
class SimulationUser:
    """Simulated user for faucet testing."""
    wallet: str
    behavior_type: str  # "normal", "abusive", "trusted", "new"
    success_rate: float
    claim_frequency: float  # claims per hour
    last_claim: float = 0.0
    total_claims: int = 0
    successful_claims: int = 0


@dataclass
class NetworkCondition:
    """Simulated network conditions."""
    network: str
    gas_price: float
    congestion_level: float  # 0-1
    success_rate: float
    timestamp: float


class FaucetSimulator:
    """Comprehensive faucet simulation with realistic scenarios."""
    
    def __init__(self, duration_hours: int = 24, users_count: int = 100):
        self.duration_hours = duration_hours
        self.users_count = users_count
        self.current_time = time.time()
        self.end_time = self.current_time + (duration_hours * 3600)
        
        # Initialize components
        self.rank_logic = RankLogicCorrelatedAlgorithm(RankConfig())
        self.users = self._create_users()
        self.network_conditions = self._create_network_conditions()
        
        # Simulation data
        self.claims_history = []
        self.rank_history = []
        self.network_history = []
        self.abuse_detections = []
        
        print(f"🚀 Starting Faucet Simulation")
        print(f"   Duration: {duration_hours} hours")
        print(f"   Users: {users_count}")
        print(f"   Networks: Sepolia, Goerli, Local")
    
    def _create_users(self) -> List[SimulationUser]:
        """Create simulated users with different behavior patterns."""
        users = []
        
        # User behavior distributions
        behaviors = {
            "normal": {"count": 0.6, "success_rate": 0.8, "frequency": 0.1},
            "trusted": {"count": 0.2, "success_rate": 0.95, "frequency": 0.05},
            "abusive": {"count": 0.15, "success_rate": 0.3, "frequency": 0.5},
            "new": {"count": 0.05, "success_rate": 0.7, "frequency": 0.2}
        }
        
        user_id = 0
        for behavior, config in behaviors.items():
            count = int(self.users_count * config["count"])
            for i in range(count):
                wallet = f"0x{user_id:040x}"
                users.append(SimulationUser(
                    wallet=wallet,
                    behavior_type=behavior,
                    success_rate=config["success_rate"] + random.uniform(-0.1, 0.1),
                    claim_frequency=config["frequency"] + random.uniform(-0.02, 0.02),
                    last_claim=random.uniform(0, 3600)  # Random start time
                ))
                user_id += 1
        
        return users
    
    def _create_network_conditions(self) -> List[NetworkCondition]:
        """Create realistic network conditions with attacks and congestion."""
        conditions = []
        
        # Normal conditions
        for hour in range(self.duration_hours):
            timestamp = self.current_time + (hour * 3600)
            
            # Sepolia network conditions (with attacks)
            if 6 <= hour <= 10:  # Attack period
                conditions.append(NetworkCondition(
                    network="sepolia",
                    gas_price=random.uniform(50, 200),
                    congestion_level=random.uniform(0.8, 1.0),
                    success_rate=random.uniform(0.3, 0.6),
                    timestamp=timestamp
                ))
            else:
                conditions.append(NetworkCondition(
                    network="sepolia",
                    gas_price=random.uniform(20, 50),
                    congestion_level=random.uniform(0.1, 0.3),
                    success_rate=random.uniform(0.8, 0.95),
                    timestamp=timestamp
                ))
            
            # Goerli network (backup)
            conditions.append(NetworkCondition(
                network="goerli",
                gas_price=random.uniform(15, 40),
                congestion_level=random.uniform(0.1, 0.4),
                success_rate=random.uniform(0.7, 0.9),
                timestamp=timestamp
            ))
        
        return conditions
    
    def _get_current_network_condition(self, network: str) -> NetworkCondition:
        """Get current network condition based on simulation time."""
        current_hour = int((time.time() - self.current_time) / 3600)
        if current_hour >= len(self.network_conditions):
            current_hour = len(self.network_conditions) - 1
        
        for condition in self.network_conditions:
            if condition.network == network and \
               abs(condition.timestamp - time.time()) < 3600:
                return condition
        
        # Default condition
        return NetworkCondition(
            network=network,
            gas_price=30,
            congestion_level=0.2,
            success_rate=0.8,
            timestamp=time.time()
        )
    
    def _simulate_user_claim(self, user: SimulationUser) -> Dict:
        """Simulate a single user claim attempt."""
        current_time = time.time()
        
        # Check if user can claim (cooldown)
        time_since_last = current_time - user.last_claim
        cooldown = 3600  # 1 hour base cooldown
        
        if time_since_last < cooldown:
            return {
                "success": False,
                "reason": "cooldown",
                "user": user.wallet,
                "timestamp": current_time
            }
        
        # Get rank-logic decision
        should_allow, reason, dynamic_rank = self.rank_logic.should_allow_claim(user.wallet)
        
        if not should_allow:
            return {
                "success": False,
                "reason": reason,
                "user": user.wallet,
                "rank": dynamic_rank,
                "timestamp": current_time
            }
        
        # Simulate network conditions
        network = "sepolia" if random.random() > 0.2 else "goerli"
        network_condition = self._get_current_network_condition(network)
        
        # Determine success based on user behavior and network conditions
        base_success = user.success_rate
        network_factor = network_condition.success_rate
        congestion_penalty = network_condition.congestion_level * 0.3
        
        final_success_rate = base_success * network_factor * (1 - congestion_penalty)
        success = random.random() < final_success_rate
        
        # Update user stats
        user.last_claim = current_time
        user.total_claims += 1
        if success:
            user.successful_claims += 1
        
        # Record feedback for rank-logic
        self.rank_logic.record_feedback(
            wallet=user.wallet,
            success=success,
            hierarchical_response=dynamic_rank / 100.0,
            dynamic_rank=dynamic_rank,
            additional_info={
                "network": network,
                "gas_price": network_condition.gas_price,
                "congestion": network_condition.congestion_level
            }
        )
        
        return {
            "success": success,
            "user": user.wallet,
            "network": network,
            "rank": dynamic_rank,
            "gas_price": network_condition.gas_price,
            "congestion": network_condition.congestion_level,
            "timestamp": current_time
        }
    
    def _detect_abuse_patterns(self) -> List[Dict]:
        """Detect abuse patterns in real-time."""
        abuse_detections = []
        
        for user in self.users:
            if user.behavior_type == "abusive":
                # Simulate abuse detection
                if user.total_claims > 5 and user.success_rate < 0.4:
                    abuse_detections.append({
                        "wallet": user.wallet,
                        "type": "high_failure_rate",
                        "severity": "high",
                        "timestamp": time.time()
                    })
                
                if user.claim_frequency > 0.3:  # Too frequent
                    abuse_detections.append({
                        "wallet": user.wallet,
                        "type": "excessive_frequency",
                        "severity": "medium",
                        "timestamp": time.time()
                    })
        
        return abuse_detections
    
    async def run_simulation(self):
        """Run the complete simulation."""
        print("\n🎬 Starting Simulation...")
        
        simulation_start = time.time()
        
        while time.time() < self.end_time:
            current_time = time.time()
            elapsed_hours = (current_time - simulation_start) / 3600
            
            # Progress update
            if int(elapsed_hours) % 2 == 0 and elapsed_hours > 0:
                print(f"⏱️  Simulation Progress: {elapsed_hours:.1f}/{self.duration_hours} hours")
            
            # Simulate user claims
            for user in self.users:
                # Determine if user should attempt claim based on frequency
                time_since_last = current_time - user.last_claim
                expected_interval = 3600 / user.claim_frequency  # Convert to seconds
                
                if time_since_last >= expected_interval:
                    claim_result = self._simulate_user_claim(user)
                    self.claims_history.append(claim_result)
                    
                    # Record rank history
                    if "rank" in claim_result:
                        self.rank_history.append({
                            "wallet": user.wallet,
                            "rank": claim_result["rank"],
                            "timestamp": current_time,
                            "behavior": user.behavior_type
                        })
            
            # Detect abuse patterns
            abuse_detections = self._detect_abuse_patterns()
            self.abuse_detections.extend(abuse_detections)
            
            # Record network conditions
            for network in ["sepolia", "goerli"]:
                condition = self._get_current_network_condition(network)
                self.network_history.append({
                    "network": network,
                    "gas_price": condition.gas_price,
                    "congestion": condition.congestion_level,
                    "success_rate": condition.success_rate,
                    "timestamp": current_time
                })
            
            # Sleep for simulation step
            await asyncio.sleep(1)  # 1 second = 1 hour in simulation
        
        print("✅ Simulation completed!")
    
    def generate_report(self):
        """Generate comprehensive simulation report."""
        print("\n📊 Simulation Report")
        print("=" * 50)
        
        # Basic statistics
        total_claims = len(self.claims_history)
        successful_claims = sum(1 for claim in self.claims_history if claim["success"])
        success_rate = successful_claims / total_claims if total_claims > 0 else 0
        
        print(f"Total Claims: {total_claims}")
        print(f"Successful Claims: {successful_claims}")
        print(f"Success Rate: {success_rate:.2%}")
        print(f"Abuse Detections: {len(self.abuse_detections)}")
        
        # User behavior analysis
        print("\n👥 User Behavior Analysis:")
        for behavior in ["normal", "trusted", "abusive", "new"]:
            behavior_users = [u for u in self.users if u.behavior_type == behavior]
            if behavior_users:
                avg_success = np.mean([u.successful_claims / max(u.total_claims, 1) for u in behavior_users])
                print(f"  {behavior.capitalize()}: {len(behavior_users)} users, {avg_success:.2%} avg success")
        
        # Network analysis
        print("\n🌐 Network Analysis:")
        for network in ["sepolia", "goerli"]:
            network_claims = [c for c in self.claims_history if c.get("network") == network]
            if network_claims:
                network_success = sum(1 for c in network_claims if c["success"]) / len(network_claims)
                avg_gas = np.mean([c.get("gas_price", 0) for c in network_claims])
                print(f"  {network.capitalize()}: {len(network_claims)} claims, {network_success:.2%} success, {avg_gas:.1f} avg gas")
        
        # Rank-logic analysis
        print("\n🧠 Rank-Logic Analysis:")
        if self.rank_history:
            avg_rank = np.mean([r["rank"] for r in self.rank_history])
            rank_std = np.std([r["rank"] for r in self.rank_history])
            print(f"  Average Rank: {avg_rank:.2f}")
            print(f"  Rank Std Dev: {rank_std:.2f}")
        
        return {
            "total_claims": total_claims,
            "successful_claims": successful_claims,
            "success_rate": success_rate,
            "abuse_detections": len(self.abuse_detections),
            "rank_history": self.rank_history,
            "network_history": self.network_history,
            "claims_history": self.claims_history
        }
    
    def plot_results(self, report: Dict):
        """Generate visualization plots."""
        print("\n📈 Generating Visualizations...")
        
        # Set up the plot style
        plt.style.use('seaborn-v0_8')
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Universal Faucet Simulation Results', fontsize=16, fontweight='bold')
        
        # 1. Success Rate Over Time
        if report["claims_history"]:
            timestamps = [claim["timestamp"] for claim in report["claims_history"]]
            success_rates = []
            window_size = 50
            
            for i in range(len(report["claims_history"])):
                start_idx = max(0, i - window_size)
                recent_claims = report["claims_history"][start_idx:i+1]
                if recent_claims:
                    success_rate = sum(1 for c in recent_claims if c["success"]) / len(recent_claims)
                    success_rates.append(success_rate)
                else:
                    success_rates.append(0)
            
            axes[0, 0].plot(timestamps, success_rates, linewidth=2, color='green')
            axes[0, 0].set_title('Success Rate Over Time')
            axes[0, 0].set_ylabel('Success Rate')
            axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Rank Distribution
        if report["rank_history"]:
            ranks = [r["rank"] for r in report["rank_history"]]
            axes[0, 1].hist(ranks, bins=20, alpha=0.7, color='blue', edgecolor='black')
            axes[0, 1].set_title('Rank Distribution')
            axes[0, 1].set_xlabel('Rank Score')
            axes[0, 1].set_ylabel('Frequency')
            axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Network Gas Prices
        if report["network_history"]:
            sepolia_data = [h for h in report["network_history"] if h["network"] == "sepolia"]
            goerli_data = [h for h in report["network_history"] if h["network"] == "goerli"]
            
            if sepolia_data:
                sepolia_times = [h["timestamp"] for h in sepolia_data]
                sepolia_gas = [h["gas_price"] for h in sepolia_data]
                axes[1, 0].plot(sepolia_times, sepolia_gas, label='Sepolia', linewidth=2)
            
            if goerli_data:
                goerli_times = [h["timestamp"] for h in goerli_data]
                goerli_gas = [h["gas_price"] for h in goerli_data]
                axes[1, 0].plot(goerli_times, goerli_gas, label='Goerli', linewidth=2)
            
            axes[1, 0].set_title('Network Gas Prices')
            axes[1, 0].set_xlabel('Time')
            axes[1, 0].set_ylabel('Gas Price (Gwei)')
            axes[1, 0].legend()
            axes[1, 0].grid(True, alpha=0.3)
        
        # 4. User Behavior by Rank
        if report["rank_history"]:
            behavior_ranks = {}
            for r in report["rank_history"]:
                behavior = r["behavior"]
                if behavior not in behavior_ranks:
                    behavior_ranks[behavior] = []
                behavior_ranks[behavior].append(r["rank"])
            
            for behavior, ranks in behavior_ranks.items():
                axes[1, 1].hist(ranks, alpha=0.6, label=behavior.capitalize(), bins=15)
            
            axes[1, 1].set_title('Rank Distribution by User Behavior')
            axes[1, 1].set_xlabel('Rank Score')
            axes[1, 1].set_ylabel('Frequency')
            axes[1, 1].legend()
            axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('simulation_results.png', dpi=300, bbox_inches='tight')
        print("📊 Visualization saved as 'simulation_results.png'")
        
        return fig


async def main():
    """Main simulation runner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Universal Faucet Simulation")
    parser.add_argument("--duration", type=int, default=24, help="Simulation duration in hours")
    parser.add_argument("--users", type=int, default=100, help="Number of simulated users")
    parser.add_argument("--no-plot", action="store_true", help="Skip plotting")
    
    args = parser.parse_args()
    
    # Create and run simulation
    simulator = FaucetSimulator(duration_hours=args.duration, users_count=args.users)
    
    try:
        await simulator.run_simulation()
        report = simulator.generate_report()
        
        if not args.no_plot:
            simulator.plot_results(report)
        
        # Save detailed results
        with open('simulation_results.json', 'w') as f:
            json.dump(report, f, indent=2, default=str)
        print("💾 Detailed results saved as 'simulation_results.json'")
        
    except KeyboardInterrupt:
        print("\n⏹️  Simulation interrupted by user")
    except Exception as e:
        print(f"\n❌ Simulation error: {e}")


if __name__ == "__main__":
    asyncio.run(main()) 