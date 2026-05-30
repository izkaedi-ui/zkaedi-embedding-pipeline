#!/usr/bin/env python3
"""
Real Balance Checker - Check Actual Sepolia Balance
==================================================

Check your real Sepolia testnet balance and compare with simulation.
"""

import asyncio
from decimal import Decimal
from web3 import Web3


class RealBalanceChecker:
    """Check real Sepolia testnet balance."""
    
    def __init__(self, wallet_address: str):
        self.wallet_address = wallet_address
        self.w3 = None
        
        # Sepolia testnet configuration
        self.rpc_url = "https://sepolia.infura.io/v3/9aa3d95b3bc440fa88ea12eaa4456161"  # Public Infura
        self.chain_id = 11155111
    
    def connect_to_sepolia(self) -> bool:
        """Connect to Sepolia testnet."""
        try:
            # Connect to Sepolia
            self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
            
            if not self.w3.is_connected():
                print("❌ Failed to connect to Sepolia testnet")
                return False
            
            print("✅ Connected to Sepolia testnet")
            return True
            
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def get_real_balance(self) -> Decimal:
        """Get real wallet balance from blockchain."""
        try:
            if not self.w3:
                return Decimal("0")
            
            balance_wei = self.w3.eth.get_balance(self.wallet_address)
            balance_eth = self.w3.from_wei(balance_wei, 'ether')
            return Decimal(str(balance_eth))
            
        except Exception as e:
            print(f"❌ Failed to get balance: {e}")
            return Decimal("0")
    
    def get_real_gas_price(self) -> int:
        """Get real gas price from network."""
        try:
            if not self.w3:
                return 25  # Default fallback
            
            gas_price = self.w3.eth.gas_price
            return self.w3.from_wei(gas_price, 'gwei')
            
        except Exception as e:
            print(f"❌ Failed to get gas price: {e}")
            return 25  # Default fallback
    
    def get_block_number(self) -> int:
        """Get current block number."""
        try:
            if not self.w3:
                return 0
            
            return self.w3.eth.block_number
            
        except Exception as e:
            print(f"❌ Failed to get block number: {e}")
            return 0
    
    def show_real_status(self):
        """Show real blockchain status."""
        real_balance = self.get_real_balance()
        gas_price = self.get_real_gas_price()
        block_number = self.get_block_number()
        
        print("\n🌐 REAL SEPOLIA TESTNET STATUS")
        print("=" * 50)
        print(f"💰 Wallet: {self.wallet_address}")
        print(f"💎 Real Balance: {real_balance} ETH")
        print(f"⛽ Gas Price: {gas_price} gwei")
        print(f"🔢 Block Number: {block_number}")
        print(f"🌐 Network: Sepolia Testnet")
        print(f"🔗 RPC: {self.rpc_url}")
        
        # Compare with simulation
        print(f"\n📊 COMPARISON")
        print("=" * 30)
        print(f"🎭 Simulation Balance: 0.007 ETH (after 'profits')")
        print(f"💎 Real Balance: {real_balance} ETH")
        
        if real_balance > Decimal("0"):
            print(f"✅ Real balance exists!")
            print(f"📈 Difference: {real_balance - Decimal('0.01')} ETH")
        else:
            print(f"❌ No real balance found")
            print(f"💡 Your 0.01 ETH might be on a different network")
        
        print(f"\n🔗 Check on Etherscan:")
        print(f"   https://sepolia.etherscan.io/address/{self.wallet_address}")


async def main():
    """Main balance checker function."""
    print("🌐 REAL BALANCE CHECKER")
    print("=" * 40)
    
    wallet_address = "0x7e4836e7C9E9505e67b44dAA72F610716b10b383"
    
    checker = RealBalanceChecker(wallet_address)
    
    if checker.connect_to_sepolia():
        checker.show_real_status()
    else:
        print("❌ Could not connect to Sepolia testnet")
    
    print("\n✅ Balance check completed!")
    print("🎯 This shows your ACTUAL Sepolia testnet balance!")


if __name__ == "__main__":
    asyncio.run(main()) 