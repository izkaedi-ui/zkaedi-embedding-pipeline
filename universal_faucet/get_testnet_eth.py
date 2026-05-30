#!/usr/bin/env python3
"""
Get Real Testnet ETH
====================

Script to get real testnet ETH from official faucets.
"""

import requests
import time
import json

def get_sepolia_eth(wallet_address: str):
    """
    Get Sepolia testnet ETH from official faucets.
    """
    
    print(f"🌐 Getting Sepolia ETH for: {wallet_address}")
    
    # Official Sepolia faucets
    faucets = [
        {
            "name": "Alchemy Sepolia Faucet",
            "url": "https://sepoliafaucet.com/",
            "method": "web",
            "description": "Official Alchemy faucet - 0.5 ETH per day"
        },
        {
            "name": "Infura Sepolia Faucet", 
            "url": "https://www.infura.io/faucet/sepolia",
            "method": "web",
            "description": "Infura official faucet"
        },
        {
            "name": "Chainlink Faucet",
            "url": "https://faucets.chain.link/sepolia",
            "method": "web", 
            "description": "Chainlink faucet with multiple tokens"
        },
        {
            "name": "Paradigm Faucet",
            "url": "https://faucet.paradigm.xyz/",
            "method": "web",
            "description": "Paradigm's faucet - requires Twitter"
        }
    ]
    
    print("\n🎯 Official Sepolia Faucets:")
    for i, faucet in enumerate(faucets, 1):
        print(f"   {i}. {faucet['name']}")
        print(f"      📍 {faucet['url']}")
        print(f"      📝 {faucet['description']}")
        print()
    
    return faucets

def get_goerli_eth(wallet_address: str):
    """
    Get Goerli testnet ETH from official faucets.
    """
    
    print(f"🌐 Getting Goerli ETH for: {wallet_address}")
    
    # Official Goerli faucets
    faucets = [
        {
            "name": "Goerli Faucet",
            "url": "https://goerlifaucet.com/",
            "method": "web",
            "description": "Official Goerli faucet"
        },
        {
            "name": "Chainlink Goerli",
            "url": "https://faucets.chain.link/goerli",
            "method": "web",
            "description": "Chainlink Goerli faucet"
        }
    ]
    
    print("\n🎯 Official Goerli Faucets:")
    for i, faucet in enumerate(faucets, 1):
        print(f"   {i}. {faucet['name']}")
        print(f"      📍 {faucet['url']}")
        print(f"      📝 {faucet['description']}")
        print()
    
    return faucets

def check_balance_on_etherscan(wallet_address: str, network: str = "sepolia"):
    """
    Check wallet balance on Etherscan.
    """
    
    base_urls = {
        "sepolia": "https://sepolia.etherscan.io",
        "goerli": "https://goerli.etherscan.io",
        "mainnet": "https://etherscan.io"
    }
    
    if network not in base_urls:
        print(f"❌ Network {network} not supported")
        return None
    
    url = f"{base_urls[network]}/address/{wallet_address}"
    
    print(f"🔍 Check balance on {network}:")
    print(f"   📍 {url}")
    
    return url

def main():
    """Main function to get testnet ETH."""
    print("🌐 REAL TESTNET ETH FAUCETS")
    print("=" * 40)
    
    # Get wallet address
    wallet = input("Enter your wallet address: ").strip()
    if not wallet:
        wallet = "0x7e4836e7C9E9505e67b44dAA72F610716b10b383"
        print(f"🎲 Using demo wallet: {wallet}")
    
    print(f"\n🎯 Getting testnet ETH for: {wallet}")
    
    # Choose network
    networks = ["sepolia", "goerli"]
    print("\n🌐 Available testnets:")
    for i, network in enumerate(networks, 1):
        print(f"   {i}. {network.upper()}")
    
    try:
        choice = int(input("\nSelect testnet (1-2): ")) - 1
        network = networks[choice] if 0 <= choice < len(networks) else "sepolia"
    except (ValueError, IndexError):
        network = "sepolia"
        print("Using default: Sepolia")
    
    print(f"\n🚀 Getting {network.upper()} ETH...")
    
    if network == "sepolia":
        faucets = get_sepolia_eth(wallet)
    else:
        faucets = get_goerli_eth(wallet)
    
    # Show balance checker
    print("\n💰 Check Your Balance:")
    balance_url = check_balance_on_etherscan(wallet, network)
    
    print(f"\n📋 Instructions:")
    print(f"   1. Visit any of the faucets above")
    print(f"   2. Enter your wallet address: {wallet}")
    print(f"   3. Complete any required verification")
    print(f"   4. Wait for ETH to arrive (usually 1-5 minutes)")
    print(f"   5. Check balance at: {balance_url}")
    
    print(f"\n⚠️  Important Notes:")
    print(f"   • These are REAL testnet ETH (no real value)")
    print(f"   • Each faucet has daily limits")
    print(f"   • Some require social media verification")
    print(f"   • Use for development and testing only")
    
    print(f"\n🎯 Recommended:")
    print(f"   • Start with Alchemy Sepolia Faucet")
    print(f"   • Try multiple faucets for more ETH")
    print(f"   • Keep track of your testnet addresses")

if __name__ == "__main__":
    main() 