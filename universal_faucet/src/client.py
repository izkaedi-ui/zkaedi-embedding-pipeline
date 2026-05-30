#!/usr/bin/env python3
"""
Universal Faucet Client
=======================

Simple client for testing the universal faucet API with wallet signature
generation and request handling.
"""

import asyncio
import time
import json
import argparse
from typing import Dict, Optional
from eth_account import Account
from web3 import Web3
import requests

# API base URL
API_BASE_URL = "http://localhost:8000"


class FaucetClient:
    """Client for interacting with the Universal Faucet API."""
    
    def __init__(self, api_url: str = API_BASE_URL):
        self.api_url = api_url
        self.session = requests.Session()
    
    def create_signature(self, wallet: str, message: str, private_key: str) -> str:
        """
        Create a signature for a message using a private key.
        
        Args:
            wallet: Wallet address
            message: Message to sign
            private_key: Private key for signing
            
        Returns:
            Signature string
        """
        try:
            # Create account from private key
            account = Account.from_key(private_key)
            
            # Verify wallet matches
            if account.address.lower() != wallet.lower():
                raise ValueError("Wallet address doesn't match private key")
            
            # Sign message
            message_hash = Web3.keccak(text=message)
            signed_message = account.sign_message(message_hash)
            
            return signed_message.signature.hex()
            
        except Exception as e:
            print(f"Error creating signature: {e}")
            return ""
    
    def request_tokens(self, wallet: str, network: str = "sepolia", 
                      private_key: str = None) -> Dict:
        """
        Request tokens from the faucet.
        
        Args:
            wallet: Wallet address
            network: Network identifier
            private_key: Private key for signing (optional for demo)
            
        Returns:
            Response from the API
        """
        try:
            # Create message
            timestamp = int(time.time())
            message = f"Request tokens from {network} faucet at timestamp: {timestamp}"
            
            # Generate signature
            if private_key:
                signature = self.create_signature(wallet, message, private_key)
            else:
                # Demo signature (not valid for production)
                signature = "0x" + "0" * 130
            
            # Prepare request
            request_data = {
                "wallet": wallet,
                "network": network,
                "signature": signature,
                "message": message
            }
            
            # Send request
            response = self.session.post(
                f"{self.api_url}/claim",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_user_status(self, wallet: str, network: str = "sepolia") -> Dict:
        """
        Get user status from the faucet.
        
        Args:
            wallet: Wallet address
            network: Network identifier
            
        Returns:
            User status information
        """
        try:
            response = self.session.get(
                f"{self.api_url}/status/user/{wallet}",
                params={"network": network}
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {"error": str(e)}
    
    def get_network_status(self, network: str = "sepolia") -> Dict:
        """
        Get network status from the faucet.
        
        Args:
            network: Network identifier
            
        Returns:
            Network status information
        """
        try:
            response = self.session.get(
                f"{self.api_url}/status/network/{network}"
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {"error": str(e)}
    
    def get_system_stats(self) -> Dict:
        """
        Get system statistics from the faucet.
        
        Returns:
            System statistics
        """
        try:
            response = self.session.get(f"{self.api_url}/status/system")
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {"error": str(e)}
    
    def health_check(self) -> Dict:
        """
        Check system health.
        
        Returns:
            Health status
        """
        try:
            response = self.session.get(f"{self.api_url}/health")
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "error": f"HTTP {response.status_code}: {response.text}"
                }
                
        except Exception as e:
            return {"error": str(e)}


def demo_request():
    """Demo function to show how to use the client."""
    print("🚀 Universal Faucet Client Demo")
    print("=" * 40)
    
    # Create client
    client = FaucetClient()
    
    # Check health
    print("\n1. Checking system health...")
    health = client.health_check()
    print(f"Health: {json.dumps(health, indent=2)}")
    
    # Get system stats
    print("\n2. Getting system statistics...")
    stats = client.get_system_stats()
    print(f"Stats: {json.dumps(stats, indent=2)}")
    
    # Demo wallet
    demo_wallet = "0x742d35Cc6634C0532925a3b8D4C9db96C4b4d8b6"
    
    # Get user status
    print(f"\n3. Getting status for {demo_wallet}...")
    user_status = client.get_user_status(demo_wallet)
    print(f"User Status: {json.dumps(user_status, indent=2)}")
    
    # Request tokens (demo - will fail without valid signature)
    print(f"\n4. Requesting tokens for {demo_wallet}...")
    result = client.request_tokens(demo_wallet)
    print(f"Request Result: {json.dumps(result, indent=2)}")
    
    print("\n✅ Demo completed!")


def main():
    """Main function for command-line interface."""
    parser = argparse.ArgumentParser(description="Universal Faucet Client")
    parser.add_argument("--wallet", required=True, help="Wallet address")
    parser.add_argument("--network", default="sepolia", help="Network identifier")
    parser.add_argument("--private-key", help="Private key for signing")
    parser.add_argument("--action", choices=["request", "status", "health", "stats"], 
                       default="request", help="Action to perform")
    parser.add_argument("--demo", action="store_true", help="Run demo")
    
    args = parser.parse_args()
    
    if args.demo:
        demo_request()
        return
    
    # Create client
    client = FaucetClient()
    
    if args.action == "request":
        print(f"Requesting tokens for {args.wallet} on {args.network}...")
        result = client.request_tokens(args.wallet, args.network, args.private_key)
        print(json.dumps(result, indent=2))
        
    elif args.action == "status":
        print(f"Getting status for {args.wallet} on {args.network}...")
        result = client.get_user_status(args.wallet, args.network)
        print(json.dumps(result, indent=2))
        
    elif args.action == "health":
        print("Checking system health...")
        result = client.health_check()
        print(json.dumps(result, indent=2))
        
    elif args.action == "stats":
        print("Getting system statistics...")
        result = client.get_system_stats()
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main() 