#!/usr/bin/env python3
"""Environment checker for DeFi systems."""

import os


def check_environment():
    """Check if environment is properly configured."""
    print("CHECKING ENVIRONMENT CONFIGURATION")
    print("=" * 50)
    
    # Check required variables
    required_vars = [
        "NETWORK_NAME",
        "RPC_URL", 
        "WALLET_ADDRESS",
        "LOADED_ETH",
        "SIMULATION_MODE",
        "SAFE_MODE"
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"Missing environment variables: {missing_vars}")
        return False
    
    print("All required environment variables are set!")
    
    # Show current configuration
    print(f"\nCURRENT CONFIGURATION:")
    print(f"   Network: {os.getenv('NETWORK_NAME')}")
    print(f"   RPC URL: {os.getenv('RPC_URL')}")
    print(f"   Wallet: {os.getenv('WALLET_ADDRESS')}")
    print(f"   Loaded ETH: {os.getenv('LOADED_ETH')}")
    print(f"   Simulation Mode: {os.getenv('SIMULATION_MODE')}")
    print(f"   Safe Mode: {os.getenv('SAFE_MODE')}")
    print(f"   Private Key: {'SET' if os.getenv('PRIVATE_KEY') else 'NOT SET'}")
    
    if os.getenv('SIMULATION_MODE') == 'true':
        print(f"\nSIMULATION MODE ACTIVE:")
        print(f"   - Safe testing environment")
        print(f"   - No real transactions")
        print(f"   - No gas fees")
        print(f"   - Perfect for learning and testing")
    else:
        print(f"\nLIVE MODE ACTIVE:")
        print(f"   - Real transactions enabled")
        print(f"   - Gas fees will apply")
        print(f"   - Risk of losing ETH")
        print(f"   - Make sure you're ready!")
    
    return True


if __name__ == "__main__":
    check_environment() 