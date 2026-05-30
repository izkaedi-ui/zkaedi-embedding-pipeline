#!/usr/bin/env python3
"""Simple Sepolia balance checker."""

from web3 import Web3

def check_balance():
    """Check real Sepolia balance."""
    try:
        # Connect to Sepolia
        w3 = Web3(Web3.HTTPProvider('https://sepolia.infura.io/v3/9aa3d95b3bc440fa88ea12eaa4456161'))
        
        if not w3.is_connected():
            print("❌ Failed to connect to Sepolia")
            return
        
        # Your wallet address
        wallet = "0x7e4836e7C9E9505e67b44dAA72F610716b10b383"
        
        # Get balance
        balance_wei = w3.eth.get_balance(wallet)
        balance_eth = w3.from_wei(balance_wei, 'ether')
        
        print("🌐 REAL SEPOLIA BALANCE")
        print("=" * 30)
        print(f"💰 Wallet: {wallet}")
        print(f"💎 Balance: {balance_eth} ETH")
        print(f"🔢 Block: {w3.eth.block_number}")
        print(f"⛽ Gas Price: {w3.from_wei(w3.eth.gas_price, 'gwei')} gwei")
        
        if balance_eth > 0:
            print(f"✅ You have {balance_eth} ETH on Sepolia!")
        else:
            print(f"❌ No ETH found on Sepolia")
            print(f"💡 Your 0.01 ETH might be on a different network")
        
        print(f"\n🔗 Check on Etherscan:")
        print(f"   https://sepolia.etherscan.io/address/{wallet}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    check_balance() 