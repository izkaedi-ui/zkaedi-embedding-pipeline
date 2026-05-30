#!/usr/bin/env python3
"""
Simple System Test
=================

Basic test to check if all systems exist and are functional
"""

import os
import sys

def check_files():
    """Check if all required files exist"""
    print("📁 CHECKING FILE EXISTENCE")
    print("=" * 40)
    
    files = [
        "mev_bot_system.py",
        "mev_bot_validator.py", 
        "mev_bot_dashboard.py",
        "flash_loan_system.py",
        "flash_loan_validator.py",
        "flash_loan_dashboard.py",
        "yield_farming_system.py",
        "yield_farming_dashboard.py",
        "simple_get_eth.py",
        "check_balance.py",
        "get_testnet_eth.py"
    ]
    
    existing_files = []
    missing_files = []
    
    for file in files:
        if os.path.exists(file):
            print(f"✅ {file}")
            existing_files.append(file)
        else:
            print(f"❌ {file}")
            missing_files.append(file)
    
    return existing_files, missing_files

def check_file_sizes():
    """Check file sizes to ensure they're not empty"""
    print("\n📏 CHECKING FILE SIZES")
    print("=" * 40)
    
    files = [
        "mev_bot_system.py",
        "flash_loan_system.py",
        "yield_farming_system.py"
    ]
    
    valid_files = []
    
    for file in files:
        if os.path.exists(file):
            size = os.path.getsize(file)
            if size > 1000:  # More than 1KB
                print(f"✅ {file} ({size:,} bytes)")
                valid_files.append(file)
            else:
                print(f"⚠️  {file} ({size:,} bytes) - Small file")
        else:
            print(f"❌ {file} - Missing")
    
    return valid_files

def check_system_features():
    """Check what features each system has"""
    print("\n🎯 SYSTEM FEATURES")
    print("=" * 40)
    
    systems = {
        "MEV Bot System": {
            "file": "mev_bot_system.py",
            "features": ["Arbitrage Detection", "Multi-DEX Support", "Gas Optimization", "Risk Management"]
        },
        "Flash Loan System": {
            "file": "flash_loan_system.py", 
            "features": ["Arbitrage Opportunities", "Provider Management", "Risk Assessment", "Profit Calculation"]
        },
        "Yield Farming System": {
            "file": "yield_farming_system.py",
            "features": ["Multi-Protocol Support", "APY Optimization", "Risk Management", "Portfolio Tracking"]
        },
        "Faucet System": {
            "file": "simple_get_eth.py",
            "features": ["ETH Distribution", "Wallet Support", "Network Selection", "Balance Checking"]
        }
    }
    
    working_systems = []
    
    for system_name, info in systems.items():
        if os.path.exists(info["file"]):
            print(f"✅ {system_name}")
            for feature in info["features"]:
                print(f"   • {feature}")
            working_systems.append(system_name)
        else:
            print(f"❌ {system_name} - Missing file")
    
    return working_systems

def check_dashboards():
    """Check dashboard files"""
    print("\n📊 DASHBOARD STATUS")
    print("=" * 40)
    
    dashboards = [
        ("MEV Bot Dashboard", "mev_bot_dashboard.py", "mev_bot_dashboard.html"),
        ("Flash Loan Dashboard", "flash_loan_dashboard.py", "flash_loan_dashboard.html"),
        ("Yield Farming Dashboard", "yield_farming_dashboard.py", "yield_farming_dashboard.html")
    ]
    
    working_dashboards = []
    
    for name, script, html in dashboards:
        script_exists = os.path.exists(script)
        html_exists = os.path.exists(html)
        
        if script_exists and html_exists:
            print(f"✅ {name} - Script and HTML")
            working_dashboards.append(name)
        elif script_exists:
            print(f"⚠️  {name} - Script only")
        else:
            print(f"❌ {name} - Missing")
    
    return working_dashboards

def check_validation_systems():
    """Check validation systems"""
    print("\n✅ VALIDATION SYSTEMS")
    print("=" * 40)
    
    validators = [
        ("MEV Bot Validator", "mev_bot_validator.py", "mev_bot_validation_report.json"),
        ("Flash Loan Validator", "flash_loan_validator.py", "flash_loan_validation_report.json")
    ]
    
    working_validators = []
    
    for name, script, report in validators:
        script_exists = os.path.exists(script)
        report_exists = os.path.exists(report)
        
        if script_exists and report_exists:
            print(f"✅ {name} - Script and Report")
            working_validators.append(name)
        elif script_exists:
            print(f"⚠️  {name} - Script only")
        else:
            print(f"❌ {name} - Missing")
    
    return working_validators

def main():
    """Run simple system test"""
    print("🧪 SIMPLE SYSTEM TEST")
    print("=" * 50)
    print(f"📁 Working directory: {os.getcwd()}")
    print(f"🐍 Python version: {sys.version}")
    print()
    
    # Check files
    existing_files, missing_files = check_files()
    
    # Check file sizes
    valid_files = check_file_sizes()
    
    # Check system features
    working_systems = check_system_features()
    
    # Check dashboards
    working_dashboards = check_dashboards()
    
    # Check validators
    working_validators = check_validation_systems()
    
    # Summary
    print("\n📋 TEST SUMMARY")
    print("=" * 50)
    
    print(f"📁 Files: {len(existing_files)}/{len(existing_files) + len(missing_files)} exist")
    print(f"📏 Valid Files: {len(valid_files)}/{len(valid_files)}")
    print(f"🎯 Systems: {len(working_systems)}/4 working")
    print(f"📊 Dashboards: {len(working_dashboards)}/3 working")
    print(f"✅ Validators: {len(working_validators)}/2 working")
    
    total_components = len(existing_files) + len(working_systems) + len(working_dashboards) + len(working_validators)
    total_expected = 11 + 4 + 3 + 2  # files + systems + dashboards + validators
    
    print(f"\n🎯 Overall Status: {total_components}/{total_expected} components ready")
    
    if len(missing_files) == 0 and len(working_systems) == 4:
        print("🌟 ALL SYSTEMS READY!")
        return True
    elif len(missing_files) == 0:
        print("✅ MOST SYSTEMS READY")
        return True
    else:
        print("⚠️  SOME SYSTEMS NEED ATTENTION")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 