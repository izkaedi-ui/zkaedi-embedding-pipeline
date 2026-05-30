#!/usr/bin/env python3
"""
Environment Configuration for DeFi Systems
========================================

Centralized environment configuration for all DeFi systems.
"""

import os
from decimal import Decimal
from typing import Dict, Any


class DeFiEnvironment:
    """Environment configuration for DeFi systems."""
    
    def __init__(self):
        # Network Configuration
        self.NETWORK_NAME = os.getenv("NETWORK_NAME", "Sepolia")
        self.RPC_URL = os.getenv("RPC_URL", "https://sepolia.infura.io/v3/9aa3d95b3bc440fa88ea12eaa4456161")
        self.CHAIN_ID = int(os.getenv("CHAIN_ID", "11155111"))
        self.BLOCK_TIME = int(os.getenv("BLOCK_TIME", "12"))
        
        # Wallet Configuration
        self.WALLET_ADDRESS = os.getenv("WALLET_ADDRESS", "0x7e4836e7C9E9505e67b44dAA72F610716b10b383")
        self.PRIVATE_KEY = os.getenv("PRIVATE_KEY", "")  # Set this for real transactions
        self.LOADED_ETH = Decimal(os.getenv("LOADED_ETH", "0.01"))
        
        # Gas Configuration
        self.MAX_GAS_PRICE = int(os.getenv("MAX_GAS_PRICE", "50"))
        self.MAX_PRIORITY_FEE = int(os.getenv("MAX_PRIORITY_FEE", "2"))
        self.GAS_LIMIT = int(os.getenv("GAS_LIMIT", "300000"))
        
        # DeFi Protocol Addresses (Sepolia)
        self.UNISWAP_V3_FACTORY = os.getenv("UNISWAP_V3_FACTORY", "0x0227628f3F023bb0B980b67D528571c95c6DaC1c")
        self.SUSHISWAP_FACTORY = os.getenv("SUSHISWAP_FACTORY", "0x5C69bEe701ef814a2B6a3EDD4B1652CB9cc5aA6f")
        self.AAVE_LENDING_POOL = os.getenv("AAVE_LENDING_POOL", "0x6Ae43d3271ff6888e7Fc43Fd7321a503ff738951")
        self.COMPOUND_COMPTROLLER = os.getenv("COMPOUND_COMPTROLLER", "0x3d9819210A31b4961b30EF54bE2aeD79B9c9Cd3B")
        
        # Token Addresses (Sepolia)
        self.WETH_ADDRESS = os.getenv("WETH_ADDRESS", "0x7b79995e5f793A07Bc00c21412e50Ecae098E7f9")
        self.USDC_ADDRESS = os.getenv("USDC_ADDRESS", "0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238")
        self.DAI_ADDRESS = os.getenv("DAI_ADDRESS", "0x68194a729C2450ad26072b3D33ADaCbcef39A574")
        self.USDT_ADDRESS = os.getenv("USDT_ADDRESS", "0xaA8E23Fb1079EA71e0a56F48a2aA51851D8433D0")
        
        # Risk Management
        self.MAX_SLIPPAGE = Decimal(os.getenv("MAX_SLIPPAGE", "0.02"))
        self.MAX_POSITION_SIZE = Decimal(os.getenv("MAX_POSITION_SIZE", "0.005"))
        self.MIN_PROFIT_THRESHOLD = Decimal(os.getenv("MIN_PROFIT_THRESHOLD", "0.0001"))
        
        # Monitoring
        self.HEALTH_CHECK_INTERVAL = int(os.getenv("HEALTH_CHECK_INTERVAL", "30"))
        self.MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
        self.TIMEOUT = int(os.getenv("TIMEOUT", "30"))
        
        # API Keys (Optional)
        self.INFURA_PROJECT_ID = os.getenv("INFURA_PROJECT_ID", "")
        self.ALCHEMY_API_KEY = os.getenv("ALCHEMY_API_KEY", "")
        self.ETHERSCAN_API_KEY = os.getenv("ETHERSCAN_API_KEY", "")
        
        # Database Configuration
        self.DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/defi_systems.db")
        self.REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
        
        # Logging
        self.LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
        self.LOG_FILE = os.getenv("LOG_FILE", "logs/defi_systems.log")
        
        # Performance
        self.MAX_WORKERS = int(os.getenv("MAX_WORKERS", "4"))
        self.ENABLE_PROFILING = os.getenv("ENABLE_PROFILING", "true").lower() == "true"
        self.CACHE_TTL = int(os.getenv("CACHE_TTL", "300"))
        
        # Security
        self.ENABLE_AUTHENTICATION = os.getenv("ENABLE_AUTHENTICATION", "false").lower() == "true"
        self.JWT_SECRET = os.getenv("JWT_SECRET", "your_jwt_secret_here")
        self.API_RATE_LIMIT = int(os.getenv("API_RATE_LIMIT", "100"))
        
        # Dashboard Configuration
        self.DASHBOARD_PORT = int(os.getenv("DASHBOARD_PORT", "8080"))
        self.DASHBOARD_HOST = os.getenv("DASHBOARD_HOST", "0.0.0.0")
        self.ENABLE_WEBSOCKET = os.getenv("ENABLE_WEBSOCKET", "true").lower() == "true"
        
        # Feature Flags
        self.ENABLE_MEV_BOT = os.getenv("ENABLE_MEV_BOT", "true").lower() == "true"
        self.ENABLE_FLASH_LOAN = os.getenv("ENABLE_FLASH_LOAN", "true").lower() == "true"
        self.ENABLE_YIELD_FARMING = os.getenv("ENABLE_YIELD_FARMING", "true").lower() == "true"
        self.ENABLE_ARBITRAGE = os.getenv("ENABLE_ARBITRAGE", "true").lower() == "true"
        self.ENABLE_LIQUIDATION = os.getenv("ENABLE_LIQUIDATION", "true").lower() == "true"
        
        # Simulation Mode
        self.SIMULATION_MODE = os.getenv("SIMULATION_MODE", "true").lower() == "true"
        self.SAFE_MODE = os.getenv("SAFE_MODE", "true").lower() == "true"
        
        # Development
        self.DEBUG_MODE = os.getenv("DEBUG_MODE", "true").lower() == "true"
        self.ENABLE_HOT_RELOAD = os.getenv("ENABLE_HOT_RELOAD", "true").lower() == "true"
    
    def get_network_config(self) -> Dict[str, Any]:
        """Get network configuration."""
        return {
            "name": self.NETWORK_NAME,
            "rpc_url": self.RPC_URL,
            "chain_id": self.CHAIN_ID,
            "block_time": self.BLOCK_TIME
        }
    
    def get_wallet_config(self) -> Dict[str, Any]:
        """Get wallet configuration."""
        return {
            "address": self.WALLET_ADDRESS,
            "private_key": self.PRIVATE_KEY,
            "loaded_eth": self.LOADED_ETH
        }
    
    def get_gas_config(self) -> Dict[str, Any]:
        """Get gas configuration."""
        return {
            "max_gas_price": self.MAX_GAS_PRICE,
            "max_priority_fee": self.MAX_PRIORITY_FEE,
            "gas_limit": self.GAS_LIMIT
        }
    
    def get_protocol_addresses(self) -> Dict[str, Any]:
        """Get protocol addresses."""
        return {
            "uniswap_v3_factory": self.UNISWAP_V3_FACTORY,
            "sushiswap_factory": self.SUSHISWAP_FACTORY,
            "aave_lending_pool": self.AAVE_LENDING_POOL,
            "compound_comptroller": self.COMPOUND_COMPTROLLER
        }
    
    def get_token_addresses(self) -> Dict[str, Any]:
        """Get token addresses."""
        return {
            "weth": self.WETH_ADDRESS,
            "usdc": self.USDC_ADDRESS,
            "dai": self.DAI_ADDRESS,
            "usdt": self.USDT_ADDRESS
        }
    
    def get_risk_config(self) -> Dict[str, Any]:
        """Get risk management configuration."""
        return {
            "max_slippage": self.MAX_SLIPPAGE,
            "max_position_size": self.MAX_POSITION_SIZE,
            "min_profit_threshold": self.MIN_PROFIT_THRESHOLD
        }
    
    def get_feature_flags(self) -> Dict[str, Any]:
        """Get feature flags."""
        return {
            "mev_bot": self.ENABLE_MEV_BOT,
            "flash_loan": self.ENABLE_FLASH_LOAN,
            "yield_farming": self.ENABLE_YIELD_FARMING,
            "arbitrage": self.ENABLE_ARBITRAGE,
            "liquidation": self.ENABLE_LIQUIDATION
        }
    
    def show_config(self):
        """Show current configuration."""
        print("🌐 DEFI SYSTEMS ENVIRONMENT CONFIG")
        print("=" * 50)
        
        print(f"\n🌐 NETWORK CONFIGURATION")
        print(f"   Network: {self.NETWORK_NAME}")
        print(f"   RPC URL: {self.RPC_URL}")
        print(f"   Chain ID: {self.CHAIN_ID}")
        
        print(f"\n💰 WALLET CONFIGURATION")
        print(f"   Address: {self.WALLET_ADDRESS}")
        print(f"   Loaded ETH: {self.LOADED_ETH}")
        print(f"   Private Key: {'***SET***' if self.PRIVATE_KEY else 'Not Set'}")
        
        print(f"\n⛽ GAS CONFIGURATION")
        print(f"   Max Gas Price: {self.MAX_GAS_PRICE} gwei")
        print(f"   Max Priority Fee: {self.MAX_PRIORITY_FEE} gwei")
        print(f"   Gas Limit: {self.GAS_LIMIT}")
        
        print(f"\n🛡️ RISK MANAGEMENT")
        print(f"   Max Slippage: {self.MAX_SLIPPAGE * 100}%")
        print(f"   Max Position Size: {self.MAX_POSITION_SIZE} ETH")
        print(f"   Min Profit Threshold: {self.MIN_PROFIT_THRESHOLD} ETH")
        
        print(f"\n🎛️ FEATURE FLAGS")
        print(f"   MEV Bot: {'✅' if self.ENABLE_MEV_BOT else '❌'}")
        print(f"   Flash Loan: {'✅' if self.ENABLE_FLASH_LOAN else '❌'}")
        print(f"   Yield Farming: {'✅' if self.ENABLE_YIELD_FARMING else '❌'}")
        print(f"   Arbitrage: {'✅' if self.ENABLE_ARBITRAGE else '❌'}")
        print(f"   Liquidation: {'✅' if self.ENABLE_LIQUIDATION else '❌'}")
        
        print(f"\n🔧 MODE SETTINGS")
        print(f"   Simulation Mode: {'✅' if self.SIMULATION_MODE else '❌'}")
        print(f"   Safe Mode: {'✅' if self.SAFE_MODE else '❌'}")
        print(f"   Debug Mode: {'✅' if self.DEBUG_MODE else '❌'}")


# Global environment instance
env = DeFiEnvironment()


def main():
    """Show environment configuration."""
    env.show_config()
    
    print(f"\n💡 TO SET ENVIRONMENT VARIABLES:")
    print(f"   export WALLET_ADDRESS=0x7e4836e7C9E9505e67b44dAA72F610716b10b383")
    print(f"   export PRIVATE_KEY=your_private_key_here")
    print(f"   export SIMULATION_MODE=false")
    print(f"   export SAFE_MODE=false")
    
    print(f"\n⚠️ WARNING:")
    print(f"   - Keep your private key secure!")
    print(f"   - Set SIMULATION_MODE=false for real transactions")
    print(f"   - Set SAFE_MODE=false to disable safety checks")


if __name__ == "__main__":
    main() 