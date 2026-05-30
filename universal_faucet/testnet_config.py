#!/usr/bin/env python3
"""
Testnet Configuration for DeFi Systems
=====================================

Real testnet deployment with your loaded ETH on Sepolia.
"""

import os
from decimal import Decimal
from dataclasses import dataclass
from typing import Dict
from web3 import Web3
from eth_account import Account


@dataclass
class TestnetConfig:
    """Configuration for testnet deployment."""
    
    # Network Configuration
    network_name: str = "Sepolia"
    rpc_url: str = "https://sepolia.infura.io/v3/your-project-id"
    chain_id: int = 11155111
    block_time: int = 12
    
    # Your Wallet Configuration
    wallet_address: str = "0x7e4836e7C9E9505e67b44dAA72F610716b10b383"
    private_key: str = ""  # Will be loaded from environment
    loaded_eth: Decimal = Decimal("0.01")
    
    # Gas Configuration
    max_gas_price: int = 50  # gwei
    max_priority_fee: int = 2  # gwei
    gas_limit: int = 300000
    
    # DeFi Protocol Addresses (Sepolia)
    uniswap_v3_factory: str = "0x0227628f3F023bb0B980b67D528571c95c6DaC1c"
    sushiswap_factory: str = "0x5C69bEe701ef814a2B6a3EDD4B1652CB9cc5aA6f"
    aave_lending_pool: str = "0x6Ae43d3271ff6888e7Fc43Fd7321a503ff738951"
    compound_comptroller: str = "0x3d9819210A31b4961b30EF54bE2aeD79B9c9Cd3B"
    
    # Token Addresses (Sepolia)
    weth_address: str = "0x7b79995e5f793A07Bc00c21412e50Ecae098E7f9"
    usdc_address: str = "0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238"
    dai_address: str = "0x68194a729C2450ad26072b3D33ADaCbcef39A574"
    usdt_address: str = "0xaA8E23Fb1079EA71e0a56F48a2aA51851D8433D0"
    
    # DEX Pool Addresses (Sepolia)
    uniswap_pools: Dict[str, str] = None
    sushiswap_pools: Dict[str, str] = None
    
    # Risk Management
    max_slippage: Decimal = Decimal("0.02")  # 2%
    max_position_size: Decimal = Decimal("0.005")  # 50% of loaded ETH
    min_profit_threshold: Decimal = Decimal("0.0001")  # 0.01 ETH
    
    # Monitoring
    health_check_interval: int = 30  # seconds
    max_retries: int = 3
    timeout: int = 30
    
    def __post_init__(self):
        """Initialize pool addresses."""
        if self.uniswap_pools is None:
            self.uniswap_pools = {
                "ETH_USDC": "0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8",
                "ETH_DAI": "0xC2e9F25Be6257c210d7Adf0D4Cd6E3E881ba25f8",
                "USDC_DAI": "0x7858E59e0C01EA06Df3aF3D20aC7B0003275D4Bf"
            }
        
        if self.sushiswap_pools is None:
            self.sushiswap_pools = {
                "ETH_USDC": "0x397FF1542f962076d0BFE58eA045FfA2d347ACa0",
                "ETH_DAI": "0xC3D03e4F041Fd4cD388c549Ce2A29a9E5070252d",
                "USDC_DAI": "0x34965ba0ac2451A34a0471F04CCa3F990b8dea5a"
            }
    
    def get_web3(self) -> Web3:
        """Get Web3 instance for testnet."""
        return Web3(Web3.HTTPProvider(self.rpc_url))
    
    def get_account(self) -> Account:
        """Get account from private key."""
        if not self.private_key:
            # Try to load from environment
            self.private_key = os.getenv("PRIVATE_KEY", "")
        
        if not self.private_key:
            raise ValueError("Private key not found. Set PRIVATE_KEY environment variable.")
        
        return Account.from_key(self.private_key)
    
    def validate_network(self) -> bool:
        """Validate network connection."""
        try:
            w3 = self.get_web3()
            return w3.is_connected()
        except Exception as e:
            print(f"❌ Network validation failed: {e}")
            return False
    
    def get_balance(self) -> Decimal:
        """Get current ETH balance."""
        try:
            w3 = self.get_web3()
            balance_wei = w3.eth.get_balance(self.wallet_address)
            balance_eth = w3.from_wei(balance_wei, 'ether')
            return Decimal(str(balance_eth))
        except Exception as e:
            print(f"❌ Failed to get balance: {e}")
            return Decimal("0")
    
    def estimate_gas_price(self) -> int:
        """Estimate current gas price."""
        try:
            w3 = self.get_web3()
            gas_price = w3.eth.gas_price
            return w3.from_wei(gas_price, 'gwei')
        except Exception as e:
            print(f"❌ Failed to estimate gas price: {e}")
            return self.max_gas_price
    
    def is_network_congested(self) -> bool:
        """Check if network is congested."""
        gas_price = self.estimate_gas_price()
        return gas_price > self.max_gas_price
    
    def get_safe_gas_price(self) -> int:
        """Get safe gas price for transactions."""
        current_gas = self.estimate_gas_price()
        return min(current_gas, self.max_gas_price)


class TestnetDeFiManager:
    """Manager for testnet DeFi operations."""
    
    def __init__(self, config: TestnetConfig):
        self.config = config
        self.w3 = config.get_web3()
        self.account = config.get_account()
        
    def validate_setup(self) -> bool:
        """Validate complete setup."""
        print("🔍 Validating Testnet Setup...")
        
        checks = [
            ("Network Connection", self.config.validate_network()),
            ("Wallet Balance", self.config.get_balance() > 0),
            ("Account Setup", self.account.address == self.config.wallet_address),
        ]
        
        all_passed = True
        for check_name, result in checks:
            status = "✅" if result else "❌"
            print(f"   {status} {check_name}")
            if not result:
                all_passed = False
        
        return all_passed
    
    def show_network_status(self):
        """Show current network status."""
        print("\n🌐 NETWORK STATUS")
        print("=" * 30)
        
        balance = self.config.get_balance()
        gas_price = self.config.estimate_gas_price()
        is_congested = self.config.is_network_congested()
        
        print(f"💰 Balance: {balance} ETH")
        print(f"⛽ Gas Price: {gas_price} gwei")
        print(f"🚦 Network: {'🟡 Congested' if is_congested else '🟢 Normal'}")
        print(f"🔗 RPC: {self.config.rpc_url}")
        print(f"🏦 Wallet: {self.config.wallet_address}")
    
    def can_execute_transaction(self, amount: Decimal) -> bool:
        """Check if transaction can be executed safely."""
        balance = self.config.get_balance()
        gas_cost = Decimal(str(self.config.gas_limit * self.config.estimate_gas_price() * 1e-9))
        total_cost = amount + gas_cost
        
        return balance >= total_cost
    
    def execute_safe_transaction(self, to_address: str, amount: Decimal, description: str = ""):
        """Execute a safe transaction with cascade protection."""
        print(f"\n🚀 Executing Transaction: {description}")
        print("=" * 50)
        
        # Pre-flight checks
        if not self.can_execute_transaction(amount):
            print("❌ Insufficient balance for transaction")
            return False
        
        if self.config.is_network_congested():
            print("⚠️ Network is congested - using fallback gas strategy")
            gas_price = self.config.get_safe_gas_price()
        else:
            gas_price = self.config.estimate_gas_price()
        
        try:
            # Build transaction
            transaction = {
                'to': to_address,
                'value': self.w3.to_wei(amount, 'ether'),
                'gas': self.config.gas_limit,
                'gasPrice': self.w3.to_wei(gas_price, 'gwei'),
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'chainId': self.config.chain_id
            }
            
            # Sign and send
            signed_txn = self.account.sign_transaction(transaction)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            print(f"✅ Transaction sent!")
            print(f"🔗 Hash: {tx_hash.hex()}")
            print(f"💰 Amount: {amount} ETH")
            print(f"⛽ Gas Price: {gas_price} gwei")
            
            return True
            
        except Exception as e:
            print(f"❌ Transaction failed: {e}")
            return False


def create_testnet_config() -> TestnetConfig:
    """Create testnet configuration."""
    return TestnetConfig()


def main():
    """Test testnet configuration."""
    print("🌐 TESTNET CONFIGURATION")
    print("=" * 40)
    
    # Create config
    config = create_testnet_config()
    manager = TestnetDeFiManager(config)
    
    # Validate setup
    if not manager.validate_setup():
        print("\n❌ Testnet setup validation failed!")
        print("Please check your configuration and network connection.")
        return
    
    # Show status
    manager.show_network_status()
    
    print("\n✅ Testnet configuration ready!")
    print("🎯 Your DeFi systems can now use real Sepolia testnet!")


if __name__ == "__main__":
    main() 