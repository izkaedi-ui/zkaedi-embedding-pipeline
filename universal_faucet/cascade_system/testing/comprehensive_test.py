#!/usr/bin/env python3
"""
Comprehensive System Test
========================

Test all systems: Faucet, MEV Bot, Flash Loan, Yield Farming, Dashboards, Validation
"""

import subprocess
import sys
import time
import os

def test_faucet_system():
    """Test ETH distribution from faucet"""
    print("🧪 TESTING FAUCET SYSTEM")
    print("=" * 40)
    
    try:
        # Test faucet server
        print("1. Testing faucet server...")
        result = subprocess.run([sys.executable, "simple_get_eth.py"], 
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ Faucet system working")
            return True
        else:
            print("❌ Faucet system failed")
            return False
            
    except Exception as e:
        print(f"❌ Faucet test error: {e}")
        return False

def test_mev_bot():
    """Test MEV bot arbitrage detection"""
    print("\n🤖 TESTING MEV BOT SYSTEM")
    print("=" * 40)
    
    try:
        # Test MEV bot
        print("1. Testing MEV bot opportunity detection...")
        result = subprocess.run([sys.executable, "mev_bot_system.py"], 
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ MEV bot working")
            
            # Test validation
            print("2. Testing MEV bot validation...")
            val_result = subprocess.run([sys.executable, "mev_bot_validator.py"], 
                                      capture_output=True, text=True, timeout=30)
            
            if val_result.returncode == 0:
                print("✅ MEV validation working")
                return True
            else:
                print("❌ MEV validation failed")
                return False
        else:
            print("❌ MEV bot failed")
            return False
            
    except Exception as e:
        print(f"❌ MEV bot test error: {e}")
        return False

def test_flash_loan():
    """Test flash loan system"""
    print("\n⚡ TESTING FLASH LOAN SYSTEM")
    print("=" * 40)
    
    try:
        # Test flash loan system
        print("1. Testing flash loan engine...")
        result = subprocess.run([sys.executable, "flash_loan_system.py"], 
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ Flash loan system working")
            
            # Test validation
            print("2. Testing flash loan validation...")
            val_result = subprocess.run([sys.executable, "flash_loan_validator.py"], 
                                      capture_output=True, text=True, timeout=30)
            
            if val_result.returncode == 0:
                print("✅ Flash loan validation working")
                return True
            else:
                print("❌ Flash loan validation failed")
                return False
        else:
            print("❌ Flash loan system failed")
            return False
            
    except Exception as e:
        print(f"❌ Flash loan test error: {e}")
        return False

def test_yield_farming():
    """Test yield farming system"""
    print("\n🌾 TESTING YIELD FARMING SYSTEM")
    print("=" * 40)
    
    try:
        # Test yield farming
        print("1. Testing yield farming engine...")
        result = subprocess.run([sys.executable, "yield_farming_system.py"], 
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ Yield farming system working")
            return True
        else:
            print("❌ Yield farming system failed")
            return False
            
    except Exception as e:
        print(f"❌ Yield farming test error: {e}")
        return False

def test_dashboards():
    """Test dashboard generation"""
    print("\n📊 TESTING DASHBOARD GENERATION")
    print("=" * 40)
    
    dashboards = [
        ("MEV Bot Dashboard", "mev_bot_dashboard.py"),
        ("Flash Loan Dashboard", "flash_loan_dashboard.py"),
        ("Yield Farming Dashboard", "yield_farming_dashboard.py")
    ]
    
    success_count = 0
    
    for name, script in dashboards:
        try:
            print(f"1. Testing {name}...")
            result = subprocess.run([sys.executable, script], 
                                  capture_output=True, text=True, timeout=20)
            
            if result.returncode == 0:
                print(f"✅ {name} working")
                success_count += 1
            else:
                print(f"❌ {name} failed")
                
        except Exception as e:
            print(f"❌ {name} test error: {e}")
    
    return success_count > 0

def test_validation_systems():
    """Test validation systems"""
    print("\n✅ TESTING VALIDATION SYSTEMS")
    print("=" * 40)
    
    validators = [
        ("MEV Bot Validator", "mev_bot_validator.py"),
        ("Flash Loan Validator", "flash_loan_validator.py")
    ]
    
    success_count = 0
    
    for name, script in validators:
        try:
            print(f"1. Testing {name}...")
            result = subprocess.run([sys.executable, script], 
                                  capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                print(f"✅ {name} working")
                success_count += 1
            else:
                print(f"❌ {name} failed")
                
        except Exception as e:
            print(f"❌ {name} test error: {e}")
    
    return success_count > 0

def main():
    """Run comprehensive system test"""
    print("🧪 COMPREHENSIVE SYSTEM TEST")
    print("=" * 50)
    print(f"📁 Working directory: {os.getcwd()}")
    print(f"🐍 Python version: {sys.version}")
    print()
    
    test_results = {}
    
    # Test all systems
    test_results['faucet'] = test_faucet_system()
    test_results['mev_bot'] = test_mev_bot()
    test_results['flash_loan'] = test_flash_loan()
    test_results['yield_farming'] = test_yield_farming()
    test_results['dashboards'] = test_dashboards()
    test_results['validation'] = test_validation_systems()
    
    # Summary
    print("\n📋 TEST SUMMARY")
    print("=" * 50)
    
    passed = sum(test_results.values())
    total = len(test_results)
    
    for system, result in test_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {system.replace('_', ' ').title()}: {status}")
    
    print(f"\n🎯 Overall Result: {passed}/{total} systems working")
    
    if passed == total:
        print("🌟 ALL SYSTEMS OPERATIONAL!")
    elif passed >= total * 0.8:
        print("✅ MOST SYSTEMS WORKING")
    else:
        print("⚠️  SOME SYSTEMS NEED ATTENTION")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

# Wrapper class for modular imports
class ComprehensiveCascadeTest:
    def __init__(self):
        pass
    def run_tests(self):
        return main() 