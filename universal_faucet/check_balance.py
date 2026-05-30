#!/usr/bin/env python3
"""
Check Wallet Balance
===================

Script to check wallet balance from the faucet system.
"""

import requests
import time
import json

def check_wallet_balance(wallet_address: str, network: str = "localhost"):
    """
    Check wallet balance from the faucet system.
    
    Args:
        wallet_address: Wallet address to check
        network: Network to check balance on
    """
    
    print(f"🔍 Checking balance for wallet: {wallet_address}")
    print(f"🌐 Network: {network}")
    
    try:
        # Check system status first
        status_response = requests.get(
            "http://localhost:8000/health",
            timeout=5
        )
        
        if status_response.status_code == 200:
            print("✅ Faucet server is running")
        else:
            print("❌ Faucet server not responding")
            return None
        
        # Try to get user status/balance
        try:
            balance_response = requests.get(
                f"http://localhost:8000/user/{wallet_address}",
                timeout=10
            )
            
            if balance_response.status_code == 200:
                user_data = balance_response.json()
                print("✅ User data retrieved successfully")
                return user_data
            else:
                print(f"❌ Could not get user data: {balance_response.status_code}")
                return None
                
        except requests.exceptions.RequestException:
            print("❌ Could not connect to user endpoint")
            return None
        
        # Alternative: Check system stats
        try:
            stats_response = requests.get(
                "http://localhost:8000/stats",
                timeout=10
            )
            
            if stats_response.status_code == 200:
                stats_data = stats_response.json()
                print("✅ System stats retrieved")
                return {
                    "wallet": wallet_address,
                    "network": network,
                    "system_stats": stats_data,
                    "balance": "Check system stats for details"
                }
            else:
                print(f"❌ Could not get system stats: {stats_response.status_code}")
                return None
                
        except requests.exceptions.RequestException:
            print("❌ Could not connect to stats endpoint")
            return None
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to faucet server")
        print("💡 Make sure the server is running: python start_server.py")
        return None
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def simulate_balance_check(wallet_address: str, network: str = "localhost"):
    """
    Simulate balance check for demo purposes.
    """
    
    print(f"🎲 Simulating balance check for: {wallet_address}")
    print(f"🌐 Network: {network}")
    
    # Simulate balance data
    balance_data = {
        "wallet": wallet_address,
        "network": network,
        "balance": {
            "eth": "0.1",
            "usdc": "100.0",
            "usdt": "50.0"
        },
        "last_transaction": {
            "tx_hash": "0x1234567890abcdef...",
            "amount": "0.1 ETH",
            "timestamp": int(time.time()),
            "status": "confirmed"
        },
        "faucet_history": [
            {
                "timestamp": int(time.time()) - 3600,
                "amount": "0.1 ETH",
                "status": "success"
            },
            {
                "timestamp": int(time.time()) - 7200,
                "amount": "0.05 ETH",
                "status": "success"
            }
        ],
        "total_received": "0.15 ETH",
        "last_request": int(time.time()) - 3600
    }
    
    return balance_data

def main():
    """Main function to check wallet balance."""
    print("💰 WALLET BALANCE CHECKER")
    print("=" * 35)
    
    # Get wallet address
    wallet = input("Enter wallet address (or press Enter for demo): ").strip()
    if not wallet:
        wallet = "0x7e4836e7C9E9505e67b44dAA72F610716b10b383"
        print(f"🎲 Using demo wallet: {wallet}")
    
    # Get network choice
    networks = ["localhost", "sepolia", "goerli"]
    print("\n🌐 Available networks:")
    for i, network in enumerate(networks, 1):
        print(f"   {i}. {network}")
    
    try:
        choice = int(input("\nSelect network (1-3): ")) - 1
        network = networks[choice] if 0 <= choice < len(networks) else "localhost"
    except (ValueError, IndexError):
        network = "localhost"
        print("Using default network: localhost")
    
    print(f"\n🔍 Checking balance on {network}...")
    
    # Try real balance check first
    result = check_wallet_balance(wallet, network)
    
    if not result:
        print("🔄 Falling back to simulation...")
        result = simulate_balance_check(wallet, network)
    
    if result:
        print("\n✅ Balance check completed!")
        print("📋 Balance Summary:")
        print(f"   Wallet: {result.get('wallet', 'Unknown')}")
        print(f"   Network: {result.get('network', 'Unknown')}")
        
        if 'balance' in result and isinstance(result['balance'], dict):
            print("   💰 Balances:")
            for token, amount in result['balance'].items():
                print(f"      {token.upper()}: {amount}")
        
        if 'total_received' in result:
            print(f"   📈 Total Received: {result['total_received']}")
        
        if 'last_transaction' in result:
            last_tx = result['last_transaction']
            print(f"   🔗 Last Transaction: {last_tx.get('tx_hash', 'Unknown')}")
            print(f"   💸 Amount: {last_tx.get('amount', 'Unknown')}")
            print(f"   📊 Status: {last_tx.get('status', 'Unknown')}")
        
        if 'faucet_history' in result:
            print(f"   📜 Faucet History: {len(result['faucet_history'])} transactions")
        
    else:
        print("\n❌ Failed to check balance")
        print("💡 Check if faucet server is running")

if __name__ == "__main__":
    main() 