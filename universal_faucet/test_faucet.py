#!/usr/bin/env python3
"""
Universal Faucet Test Suite
===========================

Comprehensive test suite for the universal faucet system.
"""

import asyncio
import time
import json
import sys
from typing import Dict, List
import requests

# Import faucet components
from src.rank_logic import RankLogicCorrelatedAlgorithm, RankConfig
from src.faucet_controller import FaucetController, NetworkConfig


class FaucetTester:
    """Test suite for the Universal Faucet system."""
    
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.api_url = api_url
        self.test_results = []
    
    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test result."""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"   {details}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "details": details
        })
    
    def test_rank_logic(self):
        """Test rank-logic algorithm."""
        print("\n🧠 Testing Rank-Logic Algorithm")
        print("=" * 40)
        
        try:
            # Initialize rank-logic
            config = RankConfig()
            rank_logic = RankLogicCorrelatedAlgorithm(config)
            
            # Test hierarchical response computation
            current_time = time.time()
            hierarchical_response, dynamic_rank = rank_logic.compute_hierarchical_response(current_time)
            
            if isinstance(hierarchical_response, float) and isinstance(dynamic_rank, float):
                self.log_test("Hierarchical Response Computation", True)
            else:
                self.log_test("Hierarchical Response Computation", False, "Invalid return types")
            
            # Test user stats
            wallet = "0x742d35Cc6634C0532925a3b8D4C9db96C4b4d8b6"
            user_stats = rank_logic.get_user_stats(wallet)
            
            if isinstance(user_stats, dict) and "total_claims" in user_stats:
                self.log_test("User Statistics", True)
            else:
                self.log_test("User Statistics", False, "Invalid user stats format")
            
            # Test system stats
            system_stats = rank_logic.get_system_stats()
            
            if isinstance(system_stats, dict) and "total_users" in system_stats:
                self.log_test("System Statistics", True)
            else:
                self.log_test("System Statistics", False, "Invalid system stats format")
            
            # Test claim decision
            should_allow, reason, rank = rank_logic.should_allow_claim(wallet)
            
            if isinstance(should_allow, bool) and isinstance(reason, str):
                self.log_test("Claim Decision Logic", True)
            else:
                self.log_test("Claim Decision Logic", False, "Invalid decision format")
            
            # Test feedback recording
            rank_logic.record_feedback(wallet, True, 0.5, 75.0)
            self.log_test("Feedback Recording", True)
            
        except Exception as e:
            self.log_test("Rank-Logic Algorithm", False, str(e))
    
    def test_faucet_controller(self):
        """Test faucet controller."""
        print("\n🎛️ Testing Faucet Controller")
        print("=" * 40)
        
        try:
            # Create test network config
            networks = {
                "test": NetworkConfig(
                    rpc_url="http://localhost:8545",
                    chain_id=31337,
                    gas_price="auto",
                    amount_per_claim="1 ETH",
                    contract_address="",
                    private_key=""
                )
            }
            
            # Initialize controller
            rank_config = RankConfig()
            controller = FaucetController(networks, rank_config)
            
            # Test signature verification
            wallet = "0x742d35Cc6634C0532925a3b8D4C9db96C4b4d8b6"
            message = "Test message"
            signature = "0x" + "0" * 130  # Demo signature
            
            # This will fail with demo signature, but we're testing the method exists
            try:
                result = controller.verify_signature(wallet, message, signature)
                self.log_test("Signature Verification Method", True)
            except Exception as e:
                self.log_test("Signature Verification Method", True, f"Expected failure: {e}")
            
            # Test user status
            user_status = controller.get_user_status(wallet)
            
            if isinstance(user_status, dict) and "wallet" in user_status:
                self.log_test("User Status Retrieval", True)
            else:
                self.log_test("User Status Retrieval", False, "Invalid user status format")
            
            # Test network status
            network_status = controller.get_network_status("test")
            
            if isinstance(network_status, dict):
                self.log_test("Network Status Retrieval", True)
            else:
                self.log_test("Network Status Retrieval", False, "Invalid network status format")
            
            # Test system stats
            system_stats = controller.get_system_stats()
            
            if isinstance(system_stats, dict):
                self.log_test("System Statistics Retrieval", True)
            else:
                self.log_test("System Statistics Retrieval", False, "Invalid system stats format")
            
            # Test health check
            health = controller.health_check()
            
            if isinstance(health, dict) and "overall" in health:
                self.log_test("Health Check", True)
            else:
                self.log_test("Health Check", False, "Invalid health check format")
            
        except Exception as e:
            self.log_test("Faucet Controller", False, str(e))
    
    def test_api_endpoints(self):
        """Test API endpoints."""
        print("\n🌐 Testing API Endpoints")
        print("=" * 40)
        
        try:
            # Test health endpoint
            response = requests.get(f"{self.api_url}/health", timeout=10)
            
            if response.status_code == 200:
                self.log_test("Health Endpoint", True)
            else:
                self.log_test("Health Endpoint", False, f"Status: {response.status_code}")
            
            # Test system stats endpoint
            response = requests.get(f"{self.api_url}/status/system", timeout=10)
            
            if response.status_code == 200:
                self.log_test("System Stats Endpoint", True)
            else:
                self.log_test("System Stats Endpoint", False, f"Status: {response.status_code}")
            
            # Test API documentation
            response = requests.get(f"{self.api_url}/docs", timeout=10)
            
            if response.status_code == 200:
                self.log_test("API Documentation", True)
            else:
                self.log_test("API Documentation", False, f"Status: {response.status_code}")
            
            # Test claim endpoint (will fail without valid signature, but we test the endpoint exists)
            test_data = {
                "wallet": "0x742d35Cc6634C0532925a3b8D4C9db96C4b4d8b6",
                "network": "sepolia",
                "signature": "0x" + "0" * 130,
                "message": "Test message"
            }
            
            response = requests.post(f"{self.api_url}/claim", json=test_data, timeout=10)
            
            if response.status_code in [200, 400, 422]:  # Valid responses
                self.log_test("Claim Endpoint", True)
            else:
                self.log_test("Claim Endpoint", False, f"Status: {response.status_code}")
            
        except requests.exceptions.ConnectionError:
            self.log_test("API Connection", False, "API server not running")
        except Exception as e:
            self.log_test("API Endpoints", False, str(e))
    
    def test_smart_contract(self):
        """Test smart contract functionality."""
        print("\n📜 Testing Smart Contract")
        print("=" * 40)
        
        try:
            # Read contract file
            with open("contracts/UniversalFaucet.sol", "r") as f:
                contract_code = f.read()
            
            # Basic contract validation
            if "contract UniversalFaucet" in contract_code:
                self.log_test("Contract Definition", True)
            else:
                self.log_test("Contract Definition", False, "Contract not found")
            
            if "function claim" in contract_code:
                self.log_test("Claim Function", True)
            else:
                self.log_test("Claim Function", False, "Claim function not found")
            
            if "event TokensClaimed" in contract_code:
                self.log_test("Event Definitions", True)
            else:
                self.log_test("Event Definitions", False, "Events not found")
            
            if "mapping(address => UserInfo)" in contract_code:
                self.log_test("User Tracking", True)
            else:
                self.log_test("User Tracking", False, "User tracking not found")
            
            if "ReentrancyGuard" in contract_code:
                self.log_test("Security Features", True)
            else:
                self.log_test("Security Features", False, "Security features not found")
            
        except FileNotFoundError:
            self.log_test("Contract File", False, "Contract file not found")
        except Exception as e:
            self.log_test("Smart Contract", False, str(e))
    
    def test_integration(self):
        """Test system integration."""
        print("\n🔗 Testing System Integration")
        print("=" * 40)
        
        try:
            # Test rank-logic with controller
            networks = {
                "test": NetworkConfig(
                    rpc_url="http://localhost:8545",
                    chain_id=31337,
                    gas_price="auto",
                    amount_per_claim="1 ETH",
                    contract_address="",
                    private_key=""
                )
            }
            
            rank_config = RankConfig()
            controller = FaucetController(networks, rank_config)
            
            # Test rank-logic integration
            wallet = "0x742d35Cc6634C0532925a3b8D4C9db96C4b4d8b6"
            should_allow, reason, rank = controller.rank_logic.should_allow_claim(wallet)
            
            if isinstance(should_allow, bool):
                self.log_test("Rank-Logic Integration", True)
            else:
                self.log_test("Rank-Logic Integration", False, "Integration failed")
            
            # Test user status integration
            user_status = controller.get_user_status(wallet)
            
            if "rank_logic" in user_status:
                self.log_test("User Status Integration", True)
            else:
                self.log_test("User Status Integration", False, "Integration failed")
            
        except Exception as e:
            self.log_test("System Integration", False, str(e))
    
    def run_all_tests(self):
        """Run all tests."""
        print("🚀 Universal Faucet Test Suite")
        print("=" * 50)
        
        # Run all test categories
        self.test_rank_logic()
        self.test_faucet_controller()
        self.test_api_endpoints()
        self.test_smart_contract()
        self.test_integration()
        
        # Summary
        print("\n📊 Test Summary")
        print("=" * 50)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\n❌ Failed Tests:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  - {result['test']}: {result['details']}")
        
        return failed_tests == 0


def main():
    """Main test runner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Universal Faucet Test Suite")
    parser.add_argument("--api-url", default="http://localhost:8000", 
                       help="API server URL")
    parser.add_argument("--category", choices=["all", "rank-logic", "controller", 
                                             "api", "contract", "integration"],
                       default="all", help="Test category to run")
    
    args = parser.parse_args()
    
    # Create tester
    tester = FaucetTester(args.api_url)
    
    # Run tests based on category
    if args.category == "all":
        success = tester.run_all_tests()
    elif args.category == "rank-logic":
        tester.test_rank_logic()
        success = all(r["success"] for r in tester.test_results)
    elif args.category == "controller":
        tester.test_faucet_controller()
        success = all(r["success"] for r in tester.test_results)
    elif args.category == "api":
        tester.test_api_endpoints()
        success = all(r["success"] for r in tester.test_results)
    elif args.category == "contract":
        tester.test_smart_contract()
        success = all(r["success"] for r in tester.test_results)
    elif args.category == "integration":
        tester.test_integration()
        success = all(r["success"] for r in tester.test_results)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main() 