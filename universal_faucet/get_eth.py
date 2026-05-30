#!/usr/bin/env python3
"""
Get ETH from Universal Faucet
=============================

Simple script to request ETH from the universal faucet.
"""

import requests
import time
import json
from eth_account import Account
from web3 import Web3

def get_eth_from_faucet(wallet_address: str = None, network: str = "sepolia"):
    """
    Get ETH from the faucet.
    
    Args:
        wallet_address: Your wallet address (optional - will generate demo address)
        network: Network to get ETH from (default: sepolia)
    """
    
    # Generate a demo wallet if none provided
    if not wallet_address:
        account = Account.create()
        wallet_address = account.address
        private_key = account.key.hex()
        print(f"🎲 Generated demo wallet: {wallet_address}")
        print(f"🔑 Private key: {private_key}")
        print("⚠️  This is a demo wallet - don't use for real funds!")
    else:
        private_key = None
    
    # Create message for signing
    timestamp = int(time.time())
    message = f"Request tokens from {network} faucet at timestamp: {timestamp}"
    
    # Generate signature
    if private_key:
        account = Account.from_key(private_key)
        message_hash = Web3.keccak(text=message)
        signed_message = account.sign_message(message_hash)
        signature = signed_message.signature.hex()
    else:
        # Demo signature
        signature = "0x" + "0" * 130
    
    # Prepare request
    request_data = {
        "wallet": wallet_address,
        "network": network,
        "signature": signature,
        "message": message
    }
    
    print(f"🚀 Requesting ETH from {network} faucet...")
    print(f"📝 Wallet: {wallet_address}")
    print(f"⏰ Timestamp: {timestamp}")
    
    try:
        # Try to connect to the faucet API
        response = requests.post(
            "http://localhost:8000/claim",
            json=request_data,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Success! ETH sent to your wallet!")
            print(f"💰 Amount: {result.get('amount', 'Unknown')} ETH")
            print(f"🔗 Transaction: {result.get('tx_hash', 'Pending')}")
            print(f"📊 Status: {result.get('status', 'Success')}")
            return result
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"📄 Response: {response.text}")
            return None
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to faucet server")
        print("🔧 Starting faucet server...")
        
        # Try to start the server
        import subprocess
        import sys
        import os
        
        try:
            # Start the server in background
            server_process = subprocess.Popen([
                sys.executable, "start_server.py"
            ], cwd=os.getcwd())
            
            print("⏳ Waiting for server to start...")
            time.sleep(5)
            
            # Try again
            response = requests.post(
                "http://localhost:8000/claim",
                json=request_data,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Success! ETH sent to your wallet!")
                print(f"💰 Amount: {result.get('amount', 'Unknown')} ETH")
                print(f"🔗 Transaction: {result.get('tx_hash', 'Pending')}")
                return result
            else:
                print(f"❌ Still can't connect: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Failed to start server: {e}")
            print("💡 Manual steps:")
            print("   1. Open a new terminal")
            print("   2. Navigate to universal_faucet directory")
            print("   3. Run: python start_server.py")
            print("   4. Then run this script again")
            return None
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def main():
    """Main function to get ETH from faucet."""
    print("🎯 UNIVERSAL FAUCET - GET ETH")
    print("=" * 40)
    
    # Get wallet address from user (optional)
    wallet = input("Enter your wallet address (or press Enter for demo wallet): ").strip()
    if not wallet:
        wallet = None
    
    # Get network choice
    networks = ["sepolia", "goerli", "localhost"]
    print("\n🌐 Available networks:")
    for i, network in enumerate(networks, 1):
        print(f"   {i}. {network}")
    
    try:
        choice = int(input("\nSelect network (1-3): ")) - 1
        network = networks[choice] if 0 <= choice < len(networks) else "sepolia"
    except (ValueError, IndexError):
        network = "sepolia"
        print("Using default network: sepolia")
    
    print(f"\n🎯 Requesting ETH from {network} faucet...")
    
    # Get ETH
    result = get_eth_from_faucet(wallet, network)
    
    if result:
        print("\n🎉 ETH successfully requested!")
        print("📋 Summary:")
        print(f"   Network: {network}")
        print(f"   Wallet: {result.get('wallet', 'Unknown')}")
        print(f"   Amount: {result.get('amount', 'Unknown')} ETH")
        print(f"   Status: {result.get('status', 'Success')}")
    else:
        print("\n❌ Failed to get ETH from faucet")
        print("💡 Try again or check server status")

if __name__ == "__main__":
    main() 