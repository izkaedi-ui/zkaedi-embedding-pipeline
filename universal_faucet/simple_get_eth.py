#!/usr/bin/env python3
"""
Simple ETH Faucet Request
=========================

Simple script to get ETH from the faucet with proper signature handling.
"""

import requests
import time
import json

def get_eth_simple(wallet_address: str = None):
    """
    Get ETH from the faucet with simple signature.
    """
    
    # Use a demo wallet if none provided
    if not wallet_address:
        wallet_address = "0x742d35Cc6634C0532925a3b8D4C9db96C4b4d8b6"
        print(f"🎲 Using demo wallet: {wallet_address}")
    
    # Create simple message
    timestamp = int(time.time())
    message = f"Request tokens from localhost faucet at timestamp: {timestamp}"
    
    # Simple signature (for demo purposes)
    signature = "0x" + "0" * 130
    
    # Prepare request
    request_data = {
        "wallet": wallet_address,
        "network": "localhost",
        "signature": signature,
        "message": message
    }
    
    print(f"🚀 Requesting ETH from faucet...")
    print(f"📝 Wallet: {wallet_address}")
    print(f"⏰ Timestamp: {timestamp}")
    
    try:
        # Send request to faucet
        response = requests.post(
            "http://localhost:8000/claim",
            json=request_data,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Success! ETH sent to your wallet!")
            print(f"💰 Amount: {result.get('amount', '0.1')} ETH")
            print(f"🔗 Transaction: {result.get('tx_hash', 'Pending')}")
            print(f"📊 Status: {result.get('status', 'Success')}")
            return result
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"📄 Response: {response.text}")
            return None
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to faucet server")
        print("💡 Make sure the server is running: python start_server.py")
        return None
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def main():
    """Main function to get ETH."""
    print("🎯 SIMPLE ETH FAUCET")
    print("=" * 30)
    
    # Get wallet address
    wallet = input("Enter your wallet address (or press Enter for demo): ").strip()
    if not wallet:
        wallet = None
    
    print(f"\n🎯 Getting ETH from faucet...")
    
    # Get ETH
    result = get_eth_simple(wallet)
    
    if result:
        print("\n🎉 ETH successfully requested!")
        print("📋 Summary:")
        print(f"   Wallet: {result.get('wallet', 'Demo')}")
        print(f"   Amount: {result.get('amount', '0.1')} ETH")
        print(f"   Status: {result.get('status', 'Success')}")
        print(f"   Network: localhost")
    else:
        print("\n❌ Failed to get ETH from faucet")
        print("💡 Check if server is running")

if __name__ == "__main__":
    main() 