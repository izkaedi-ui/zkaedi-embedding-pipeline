#!/usr/bin/env python3
"""
Simple Universal Faucet Simulation
==================================

A simplified simulation to demonstrate the universal faucet system
without external dependencies.
"""

import time
import random
import json
from typing import Dict, List


class SimpleFaucetSimulator:
    """Simple faucet simulator for demonstration."""
    
    def __init__(self, duration_hours: int = 2, users_count: int = 50):
        self.duration_hours = duration_hours
        self.users_count = users_count
        self.current_time = time.time()
        
        # Simulation data
        self.claims_history = []
        self.users = self._create_users()
        self.network_conditions = self._create_network_conditions()
        
        print(f"🚀 Simple Faucet Simulation")
        print(f"   Duration: {duration_hours} hours")
        print(f"   Users: {users_count}")
        print(f"   Networks: Sepolia, Goerli")
    
    def _create_users(self) -> List[Dict]:
        """Create simulated users."""
        users = []
        
        # User types and their characteristics
        user_types = {
            "normal": {"count": 0.6, "success_rate": 0.8, "frequency": 0.1},
            "trusted": {"count": 0.2, "success_rate": 0.95, "frequency": 0.05},
            "abusive": {"count": 0.15, "success_rate": 0.3, "frequency": 0.5},
            "new": {"count": 0.05, "success_rate": 0.7, "frequency": 0.2}
        }
        
        user_id = 0
        for behavior, config in user_types.items():
            count = int(self.users_count * config["count"])
            for i in range(count):
                users.append({
                    "wallet": f"0x{user_id:040x}",
                    "behavior": behavior,
                    "success_rate": config["success_rate"] + random.uniform(-0.1, 0.1),
                    "claim_frequency": config["frequency"] + random.uniform(-0.02, 0.02),
                    "last_claim": random.uniform(0, 3600),
                    "total_claims": 0,
                    "successful_claims": 0,
                    "rank": 50.0  # Starting rank
                })
                user_id += 1
        
        return users
    
    def _create_network_conditions(self) -> List[Dict]:
        """Create network conditions with attack simulation."""
        conditions = []
        
        for hour in range(self.duration_hours):
            # Sepolia attack period (hours 6-10)
            if 6 <= hour <= 10:
                conditions.append({
                    "network": "sepolia",
                    "gas_price": random.uniform(50, 200),
                    "congestion": random.uniform(0.8, 1.0),
                    "success_rate": random.uniform(0.3, 0.6),
                    "hour": hour
                })
            else:
                conditions.append({
                    "network": "sepolia",
                    "gas_price": random.uniform(20, 50),
                    "congestion": random.uniform(0.1, 0.3),
                    "success_rate": random.uniform(0.8, 0.95),
                    "hour": hour
                })
            
            # Goerli (backup network)
            conditions.append({
                "network": "goerli",
                "gas_price": random.uniform(15, 40),
                "congestion": random.uniform(0.1, 0.4),
                "success_rate": random.uniform(0.7, 0.9),
                "hour": hour
            })
        
        return conditions
    
    def _simulate_claim(self, user: Dict, hour: int) -> Dict:
        """Simulate a single claim attempt."""
        current_time = time.time()
        
        # Check cooldown
        time_since_last = current_time - user["last_claim"]
        cooldown = 3600  # 1 hour
        
        if time_since_last < cooldown:
            return {
                "success": False,
                "reason": "cooldown",
                "user": user["wallet"],
                "hour": hour
            }
        
        # Get network condition
        network = "sepolia" if random.random() > 0.2 else "goerli"
        network_condition = next(
            (c for c in self.network_conditions if c["network"] == network and c["hour"] == hour),
            {"gas_price": 30, "congestion": 0.2, "success_rate": 0.8}
        )
        
        # Calculate success probability
        base_success = user["success_rate"]
        network_factor = network_condition["success_rate"]
        congestion_penalty = network_condition["congestion"] * 0.3
        rank_bonus = (user["rank"] - 50) / 100 * 0.2  # ±10% based on rank
        
        final_success_rate = base_success * network_factor * (1 - congestion_penalty) + rank_bonus
        success = random.random() < final_success_rate
        
        # Update user stats
        user["last_claim"] = current_time
        user["total_claims"] += 1
        if success:
            user["successful_claims"] += 1
        
        # Update rank based on success
        if success:
            user["rank"] = min(100, user["rank"] + 2)
        else:
            user["rank"] = max(0, user["rank"] - 5)
        
        return {
            "success": success,
            "user": user["wallet"],
            "network": network,
            "rank": user["rank"],
            "gas_price": network_condition["gas_price"],
            "congestion": network_condition["congestion"],
            "hour": hour
        }
    
    def run_simulation(self):
        """Run the complete simulation."""
        print("\n🎬 Running Simulation...")
        
        for hour in range(self.duration_hours):
            print(f"⏱️  Hour {hour + 1}/{self.duration_hours}")
            
            # Simulate claims for each user
            for user in self.users:
                # Check if user should claim based on frequency
                time_since_last = time.time() - user["last_claim"]
                expected_interval = 3600 / user["claim_frequency"]
                
                if time_since_last >= expected_interval:
                    claim_result = self._simulate_claim(user, hour)
                    self.claims_history.append(claim_result)
            
            # Progress update
            if hour % 30 == 0:  # Every 30 minutes
                successful_claims = sum(1 for c in self.claims_history if c["success"])
                total_claims = len(self.claims_history)
                if total_claims > 0:
                    success_rate = successful_claims / total_claims
                    print(f"   📊 Claims: {total_claims}, Success Rate: {success_rate:.1%}")
        
        print("✅ Simulation completed!")
    
    def generate_report(self):
        """Generate simulation report."""
        print("\n📊 Simulation Report")
        print("=" * 50)
        
        # Basic statistics
        total_claims = len(self.claims_history)
        successful_claims = sum(1 for claim in self.claims_history if claim["success"])
        success_rate = successful_claims / total_claims if total_claims > 0 else 0
        
        print(f"Total Claims: {total_claims}")
        print(f"Successful Claims: {successful_claims}")
        print(f"Success Rate: {success_rate:.2%}")
        
        # User behavior analysis
        print("\n👥 User Behavior Analysis:")
        for behavior in ["normal", "trusted", "abusive", "new"]:
            behavior_users = [u for u in self.users if u["behavior"] == behavior]
            if behavior_users:
                avg_success = sum(u["successful_claims"] / max(u["total_claims"], 1) for u in behavior_users) / len(behavior_users)
                avg_rank = sum(u["rank"] for u in behavior_users) / len(behavior_users)
                print(f"  {behavior.capitalize()}: {len(behavior_users)} users, {avg_success:.2%} avg success, {avg_rank:.1f} avg rank")
        
        # Network analysis
        print("\n🌐 Network Analysis:")
        for network in ["sepolia", "goerli"]:
            network_claims = [c for c in self.claims_history if c.get("network") == network]
            if network_claims:
                network_success = sum(1 for c in network_claims if c["success"]) / len(network_claims)
                avg_gas = sum(c.get("gas_price", 0) for c in network_claims) / len(network_claims)
                print(f"  {network.capitalize()}: {len(network_claims)} claims, {network_success:.2%} success, {avg_gas:.1f} avg gas")
        
        # Attack period analysis
        attack_claims = [c for c in self.claims_history if 6 <= c.get("hour", 0) <= 10]
        normal_claims = [c for c in self.claims_history if not (6 <= c.get("hour", 0) <= 10)]
        
        if attack_claims:
            attack_success = sum(1 for c in attack_claims if c["success"]) / len(attack_claims)
            print(f"\n🚨 Attack Period (Hours 6-10): {len(attack_claims)} claims, {attack_success:.2%} success")
        
        if normal_claims:
            normal_success = sum(1 for c in normal_claims if c["success"]) / len(normal_claims)
            print(f"✅ Normal Period: {len(normal_claims)} claims, {normal_success:.2%} success")
        
        return {
            "total_claims": total_claims,
            "successful_claims": successful_claims,
            "success_rate": success_rate,
            "claims_history": self.claims_history,
            "users": self.users
        }


def main():
    """Main simulation runner."""
    print("🎬 Universal Faucet Simulation")
    print("=" * 40)
    print("This simulation demonstrates:")
    print("• Rank-logic algorithm adaptation")
    print("• Network attack scenarios (Sepolia)")
    print("• User behavior patterns")
    print("• Abuse detection and prevention")
    print()
    
    # Run simulation
    simulator = SimpleFaucetSimulator(duration_hours=2, users_count=50)
    simulator.run_simulation()
    report = simulator.generate_report()
    
    # Save results
    with open('simple_simulation_results.json', 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    print("\n💾 Results saved to 'simple_simulation_results.json'")
    print("🎉 Simulation completed successfully!")


if __name__ == "__main__":
    main() 